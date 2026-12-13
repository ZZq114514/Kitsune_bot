# tests/unit/test_ambiguity.py

"""选手重名消歧的单元测试（全部离线，网络一律 mock）。

覆盖：
  1. 多个候选 → get_player 返回 AmbiguousResult，候选数 2
  2. 唯一候选 → 直接返回 ServiceResult，不进入消歧
  3. 用户选 2 → get_player(query, page_name=第二个候选) 返回 ServiceResult
  4. 带 page_name 时不再调用候选解析
  5. 会话超时 → pop_session 返回 None
  6. 前缀搜索找同名页 / 全文搜索兜底 / display 补全与兜底

用法：
    python -m unittest tests.unit.test_ambiguity -v
"""

import sys
import time
from pathlib import Path
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

import unittest

from cache.file_cache import _cache_path
from resolvers.liquipedia_resolver import (
    PageCandidate,
    _build_display,
    resolve_page_candidates,
)
from services import AmbiguousResult, ServiceResult, get_player
from services import ambiguity_session as amb
from services.ambiguity_session import (
    STATE_ACTIVE,
    STATE_EXPIRED,
    STATE_MISSING,
    AmbiguitySession,
    has_session,
    pop_session,
    save_session,
    session_state,
)

FIXTURE_DIR = PROJECT_ROOT / "tests" / "fixtures" / "liquipedia"
DONK_HTML = (
    (FIXTURE_DIR / "Donk.html").read_text(encoding="utf-8")
    if (FIXTURE_DIR / "Donk.html").exists()
    else None
)

# 会被这些用例读到/写到的缓存键，每个用例前清一遍，避免互相串味
_CACHE_KEYS = (
    "resolve:player:zero",
    "candidates:v2:player:zero",
    "candidates:v2:player:Zero",
    "candidates:v2:player:donk",
    "player:Donk",
    "player:Zero",
    "player:BodyaN",
    "player:Zero (Serbian player)",
)

# 模拟 Liquipedia 搜索出来的两个同名选手
ZERO_CANDIDATES = [
    PageCandidate(title="Zero", display="Zero（TYLOO，中国，现役）"),
    PageCandidate(title="Zero (Serbian player)", display="Zero（塞尔维亚，退役）"),
]


def _drop_cache(*keys: str) -> None:
    """删掉指定键的磁盘缓存。"""
    for key in keys:
        path = _cache_path(key)
        if path.exists():
            path.unlink()


class TestGetPlayerAmbiguity(unittest.IsolatedAsyncioTestCase):
    """get_player 在歧义 / 唯一 / 指定页面三种情况下的行为。"""

    def setUp(self) -> None:
        amb.clear_sessions()
        _drop_cache(*_CACHE_KEYS)

    @patch("services.player_service.resolve_page_candidates", new_callable=AsyncMock)
    async def test_multiple_candidates_returns_ambiguous(self, mock_candidates):
        """多个候选 → AmbiguousResult，候选数 2，且不发请求。"""
        mock_candidates.return_value = ZERO_CANDIDATES

        result = await get_player("zero")

        self.assertIsInstance(result, AmbiguousResult)
        self.assertEqual(result.query, "zero")
        self.assertEqual(result.entity_type, "player")
        self.assertEqual(len(result.candidates), 2)
        self.assertEqual(result.candidates[1].title, "Zero (Serbian player)")
        mock_candidates.assert_awaited_once_with("zero", entity_type="player")

    @patch("services.player_service.fetch_page", new_callable=AsyncMock)
    @patch("services.player_service.resolve_page_candidates", new_callable=AsyncMock)
    async def test_single_candidate_returns_detail(self, mock_candidates, mock_fetch):
        """只有一个候选 → 直接给详情，不进入消歧。"""
        mock_candidates.return_value = [PageCandidate(title="Donk", display="Donk")]
        mock_fetch.return_value = ("Donk", DONK_HTML)

        result = await get_player("donk")

        self.assertIsInstance(result, ServiceResult)
        self.assertEqual(result.data.id, "Donk")
        mock_fetch.assert_awaited_once_with("Donk")

    @patch("services.player_service.fetch_page", new_callable=AsyncMock)
    async def test_choose_candidate_by_page_name(self, mock_fetch):
        """用户选第 2 个 → 用该页面名重查，拿到 ServiceResult。"""
        chosen = ZERO_CANDIDATES[1]
        mock_fetch.return_value = (chosen.title, DONK_HTML)

        result = await get_player("zero", page_name=chosen.title)

        self.assertIsInstance(result, ServiceResult)
        self.assertEqual(result.data.id, chosen.title)
        mock_fetch.assert_awaited_once_with(chosen.title)

    @patch("services.player_service.fetch_page", new_callable=AsyncMock)
    @patch("services.player_service.resolve_page_candidates", new_callable=AsyncMock)
    async def test_page_name_skips_resolve(self, mock_candidates, mock_fetch):
        """带 page_name 时不再搜索，直接查页面。"""
        mock_fetch.return_value = ("Zero", DONK_HTML)

        await get_player("zero", page_name="Zero")

        mock_candidates.assert_not_awaited()
        mock_fetch.assert_awaited_once_with("Zero")

    @patch("services.player_service.resolve_page_candidates", new_callable=AsyncMock)
    async def test_no_candidate_returns_none(self, mock_candidates):
        """一个候选都没有 → None。"""
        mock_candidates.return_value = []

        self.assertIsNone(await get_player("asdfgh"))


class TestResolvePageCandidates(unittest.IsolatedAsyncioTestCase):
    """候选解析层：同名页保留、打分窗口、display 补全。"""

    def setUp(self) -> None:
        _drop_cache(*_CACHE_KEYS)

    async def test_same_name_pages_survive_score_window(self):
        """回归：分差窗口不能把同名选手挤成单选。

        真实数据里 Zero 是 115 分，Zero (Li Junqi) 只有 47 分，
        只按 ">= top - 20" 过滤会只剩 Zero 一个。
        """
        prefix_items = [
            {"ns": 0, "title": "Zero"},
            {"ns": 0, "title": "Zero Tenacity"},
            {"ns": 0, "title": "Zero (Li Junqi)"},
            {"ns": 0, "title": "Zero (Su Jingshen)"},
            {"ns": 0, "title": "Zero/Results"},
            {"ns": 0, "title": "Zero (Li Junqi)/Results"},
            {"ns": 0, "title": "Zerocool"},
        ]
        with patch(
            "resolvers.liquipedia_resolver.prefix_search", new_callable=AsyncMock
        ) as mock_prefix, patch(
            "resolvers.liquipedia_resolver.search_page", new_callable=AsyncMock
        ) as mock_search, patch(
            "resolvers.liquipedia_resolver._build_display", new_callable=AsyncMock
        ) as mock_display:
            mock_search.return_value = [{"title": "Zero"}]
            mock_prefix.return_value = prefix_items
            mock_display.side_effect = lambda title, entity_type: f"{title} 的描述"

            candidates = await resolve_page_candidates("Zero", "player")

        self.assertEqual(
            sorted(c.title for c in candidates),
            ["Zero", "Zero (Li Junqi)", "Zero (Su Jingshen)"],
        )
        self.assertEqual(candidates[0].title, "Zero")      # 完全同名的排最前
        mock_search.assert_awaited_once()
        mock_prefix.assert_awaited_once()

    async def test_single_same_name_page_skips_display(self):
        """只有一个同名页 → 唯一候选，不补全描述（省一次 parse）。"""
        with patch(
            "resolvers.liquipedia_resolver.prefix_search", new_callable=AsyncMock
        ) as mock_prefix, patch(
            "resolvers.liquipedia_resolver.search_page", new_callable=AsyncMock
        ) as mock_search, patch(
            "resolvers.liquipedia_resolver._build_display", new_callable=AsyncMock
        ) as mock_display:
            mock_search.return_value = []
            mock_prefix.return_value = [{"ns": 0, "title": "Donk"}]
            mock_display.return_value = "Donk 的描述"

            candidates = await resolve_page_candidates("donk", "player")

        self.assertEqual([c.title for c in candidates], ["Donk"])
        mock_display.assert_not_awaited()

    async def test_falls_back_to_fulltext_search(self):
        """前缀搜不到时（输入不是页面名前缀）退回全文搜索 + 评分。"""
        results = [
            {"title": "Zero"},
            {"title": "Zero (Serbian player)"},
            {"title": "Team Zero"},
        ]
        with patch(
            "resolvers.liquipedia_resolver.prefix_search", new_callable=AsyncMock
        ) as mock_prefix, patch(
            "resolvers.liquipedia_resolver.search_page", new_callable=AsyncMock
        ) as mock_search, patch(
            "resolvers.liquipedia_resolver._build_display", new_callable=AsyncMock
        ) as mock_display:
            mock_prefix.return_value = []
            mock_search.return_value = results
            mock_display.side_effect = lambda title, entity_type: f"{title} 的描述"

            candidates = await resolve_page_candidates("zero", "player")

        self.assertEqual(
            [c.title for c in candidates],
            ["Zero", "Zero (Serbian player)"],
        )

    async def test_build_display_formats_player(self):
        """解析成功 → "标题（队伍，国籍，现役）"。"""
        with patch(
            "resolvers.liquipedia_resolver.fetch_page", new_callable=AsyncMock
        ) as mock_fetch:
            mock_fetch.return_value = ("Donk", DONK_HTML)
            display = await _build_display("Donk", "player")

        self.assertEqual(display, "Donk（Team Spirit，俄罗斯，现役）")

    async def test_build_display_joins_dual_nationality(self):
        """双国籍：显示 "俄罗斯 / 乌克兰"，不是只显示主国籍。"""
        html = """
        <div class="fo-nttax-infobox">
            <div class="infobox-description">Nationality:</div>
            <div>
                <span class="flag"><a href="/counterstrike/Category:Russia">
                    <img alt="Russia"/></a></span>
                <a href="/counterstrike/Category:Russia">Russia</a><br/>
                <span class="flag"><a href="/counterstrike/Category:Ukraine">
                    <img alt="Ukraine"/></a></span>
                <a href="/counterstrike/Category:Ukraine">Ukraine</a>
            </div>
        </div>
        """
        with patch(
            "resolvers.liquipedia_resolver.fetch_page", new_callable=AsyncMock
        ) as mock_fetch:
            mock_fetch.return_value = ("BodyaN", html)
            display = await _build_display("BodyaN", "player")

        self.assertEqual(display, "BodyaN（俄罗斯 / 乌克兰）")

    async def test_build_display_falls_back_to_title(self):
        """请求失败 → display 只用页面名，不抛异常。"""
        with patch(
            "resolvers.liquipedia_resolver.fetch_page", new_callable=AsyncMock
        ) as mock_fetch:
            mock_fetch.return_value = (None, None)
            display = await _build_display("Zero (Serbian player)", "player")

        self.assertEqual(display, "Zero (Serbian player)")


class TestAmbiguitySession(unittest.TestCase):
    """待消歧会话：存取、隔离、过期。"""

    def setUp(self) -> None:
        amb.clear_sessions()

    def test_save_and_pop(self):
        """存进去能取出来，取出后即删除。"""
        save_session("channel-1", "user-1", AmbiguitySession("player", "zero", ZERO_CANDIDATES))

        self.assertTrue(has_session("channel-1", "user-1"))

        session = pop_session("channel-1", "user-1")

        self.assertIsNotNone(session)
        self.assertEqual(session.query, "zero")
        self.assertEqual(len(session.candidates), 2)
        self.assertIsNone(pop_session("channel-1", "user-1"))

    def test_users_and_channels_are_isolated(self):
        """不同用户/频道互不影响。"""
        save_session("channel-1", "user-1", AmbiguitySession("player", "zero", ZERO_CANDIDATES))
        save_session("channel-1", "user-2", AmbiguitySession("player", "donk", []))
        save_session("channel-2", "user-1", AmbiguitySession("player", "m0nesy", []))

        self.assertEqual(pop_session("channel-1", "user-2").query, "donk")
        self.assertEqual(pop_session("channel-2", "user-1").query, "m0nesy")
        self.assertEqual(pop_session("channel-1", "user-1").query, "zero")

    def test_expired_session_returns_none(self):
        """超过 120 秒 → pop_session 返回 None。"""
        stale = AmbiguitySession("player", "zero", ZERO_CANDIDATES)
        stale.created_at = time.time() - amb.SESSION_TTL - 1
        save_session("channel-1", "user-1", stale)

        self.assertFalse(has_session("channel-1", "user-1"))
        self.assertIsNone(pop_session("channel-1", "user-1"))

    def test_session_state_reports_expired_once(self):
        """第一次问是 expired（顺便清掉），之后就是 missing。"""
        stale = AmbiguitySession("player", "zero", ZERO_CANDIDATES)
        stale.created_at = time.time() - amb.SESSION_TTL - 1
        save_session("channel-1", "user-1", stale)

        self.assertEqual(session_state("channel-1", "user-1"), STATE_EXPIRED)
        self.assertEqual(session_state("channel-1", "user-1"), STATE_MISSING)

    def test_fresh_session_state_is_active(self):
        save_session("channel-1", "user-1", AmbiguitySession("player", "zero", ZERO_CANDIDATES))
        self.assertEqual(session_state("channel-1", "user-1"), STATE_ACTIVE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
