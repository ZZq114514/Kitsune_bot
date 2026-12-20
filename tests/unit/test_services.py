# tests/unit/test_services.py

"""service 层联合测试：选手 + 战队。

用 mock 替换 resolver 和 api_client，隔离网络，
用真实 fixture HTML 走解析层和模型层。

用法：
    python -m unittest tests.unit.test_services -v
    python -m unittest discover -s tests -t . -v
"""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

import unittest

from services import get_player, get_team
from cache.file_cache import set_cached, get_cached
from models import Player, Team
from resolvers.liquipedia_resolver import PageCandidate

# resolve_page_candidates 的唯一候选返回值（get_player 不再调用 resolve_page）
DONK_CANDIDATES = [PageCandidate(title="Donk", display="Donk")]

FIXTURE_DIR = PROJECT_ROOT / "tests" / "fixtures" / "liquipedia"
DONK_HTML = (FIXTURE_DIR / "Donk.html").read_text(encoding="utf-8") \
    if (FIXTURE_DIR / "Donk.html").exists() else None
SPIRIT_HTML = (FIXTURE_DIR / "Team_Spirit.html").read_text(encoding="utf-8") \
    if (FIXTURE_DIR / "Team_Spirit.html").exists() else None


def _skip_if_no_fixtures(test):
    """fixture 缺失时跳过依赖解析的测试。"""
    if not DONK_HTML or not SPIRIT_HTML:
        return unittest.skip("fixture 缺失")(test)
    return test


class TestGetPlayer(unittest.IsolatedAsyncioTestCase):

    @patch("services.player_service.resolve_page_candidates", new_callable=AsyncMock)
    async def test_resolve_fails_returns_none(self, mock_resolve):
        """解析不到页面名时，不请求、不解析，直接返回 None。"""
        mock_resolve.return_value = []
        result = await get_player("asdfgh")
        self.assertIsNone(result)
        mock_resolve.assert_awaited_once_with("asdfgh", entity_type="player")

    @_skip_if_no_fixtures
    @patch("services.player_service.fetch_page", new_callable=AsyncMock)
    @patch("services.player_service.resolve_page_candidates", new_callable=AsyncMock)
    async def test_cache_hit_skips_request(self, mock_resolve, mock_fetch):
        """缓存命中时不发请求，返回 from_cache=True。"""
        mock_resolve.return_value = DONK_CANDIDATES
        # 预置缓存
        from parsers import parse_player_page
        player = parse_player_page(DONK_HTML, "Donk")
        set_cached("player:Donk", player.to_dict())

        result = await get_player("donk")

        self.assertIsNotNone(result)
        self.assertTrue(result.from_cache)
        self.assertFalse(result.stale)
        self.assertEqual(result.data.id, "Donk")
        self.assertIsNotNone(result.fetched_at)   # 回复里要显示「更新于 X 前」
        mock_fetch.assert_not_awaited()   # 关键：没有发请求

    @_skip_if_no_fixtures
    @patch("services.player_service.fetch_page", new_callable=AsyncMock)
    @patch("services.player_service.resolve_page_candidates", new_callable=AsyncMock)
    async def test_cache_older_than_ttl_refetches(self, mock_resolve, mock_fetch):
        """超过 24 小时 TTL 的缓存算未命中，必须重新拉（转会期数据会变）。"""
        mock_resolve.return_value = DONK_CANDIDATES
        mock_fetch.return_value = ("Donk", DONK_HTML)

        import json, time
        from cache.file_cache import _cache_path
        from parsers import parse_player_page
        path = _cache_path("player:Donk")
        path.parent.mkdir(parents=True, exist_ok=True)
        player = parse_player_page(DONK_HTML, "Donk")
        path.write_text(json.dumps({
            "fetched_at": time.time() - 25 * 3600,   # 25 小时前，已过 TTL
            "value": player.to_dict(),
        }, ensure_ascii=False), encoding="utf-8")

        result = await get_player("donk")

        self.assertFalse(result.from_cache)
        mock_fetch.assert_awaited_once_with("Donk")

    @_skip_if_no_fixtures
    @patch("services.player_service.fetch_page", new_callable=AsyncMock)
    @patch("services.player_service.resolve_page_candidates", new_callable=AsyncMock)
    async def test_request_success_parses_and_caches(self, mock_resolve, mock_fetch):
        """请求成功 → 解析 → 写缓存 → 返回非缓存结果。"""
        mock_resolve.return_value = DONK_CANDIDATES
        mock_fetch.return_value = ("Donk", DONK_HTML)

        # 清缓存，保证走真实路径
        from cache.file_cache import _cache_path
        p = _cache_path("player:Donk")
        if p.exists():
            p.unlink()

        result = await get_player("donk")

        self.assertIsNotNone(result)
        self.assertFalse(result.from_cache)
        self.assertEqual(result.data.id, "Donk")
        self.assertEqual(result.data.team, "Team Spirit")
        mock_fetch.assert_awaited_once_with("Donk")

        # 缓存已写入
        self.assertIsNotNone(get_cached("player:Donk", 7 * 24 * 3600))

    @_skip_if_no_fixtures
    @patch("services.player_service.fetch_page", new_callable=AsyncMock)
    @patch("services.player_service.resolve_page_candidates", new_callable=AsyncMock)
    async def test_request_fails_with_stale_cache(self, mock_resolve, mock_fetch):
        """请求失败但有过期缓存 → 返回 stale=True 的缓存结果。"""
        mock_resolve.return_value = DONK_CANDIDATES
        mock_fetch.return_value = (None, None)   # 模拟请求失败

        # 预置一份“过期”缓存（fetched_at 设很久以前）
        import json, time
        from cache.file_cache import _cache_path
        from parsers import parse_player_page
        path = _cache_path("player:Donk")
        path.parent.mkdir(parents=True, exist_ok=True)
        player = parse_player_page(DONK_HTML, "Donk")
        path.write_text(json.dumps({
            "fetched_at": time.time() - 10 * 24 * 3600,  # 10 天前，已过期
            "value": player.to_dict(),
        }, ensure_ascii=False), encoding="utf-8")

        result = await get_player("donk")

        self.assertIsNotNone(result)
        self.assertTrue(result.from_cache)
        self.assertTrue(result.stale)     # 关键：标记为过期缓存
        self.assertEqual(result.data.id, "Donk")

    @patch("services.player_service.fetch_page", new_callable=AsyncMock)
    @patch("services.player_service.resolve_page_candidates", new_callable=AsyncMock)
    async def test_request_fails_no_cache_returns_none(self, mock_resolve, mock_fetch):
        """请求失败且无缓存 → 返回 None。"""
        mock_resolve.return_value = DONK_CANDIDATES
        mock_fetch.return_value = (None, None)

        # 清缓存
        from cache.file_cache import _cache_path
        p = _cache_path("player:Donk")
        if p.exists():
            p.unlink()

        result = await get_player("donk")
        self.assertIsNone(result)


class TestGetTeam(unittest.IsolatedAsyncioTestCase):

    @patch("services.team_service.resolve_page", new_callable=AsyncMock)
    async def test_resolve_fails_returns_none(self, mock_resolve):
        mock_resolve.return_value = None
        result = await get_team("asdfgh")
        self.assertIsNone(result)
        mock_resolve.assert_awaited_once_with("asdfgh", entity_type="team")

    @_skip_if_no_fixtures
    @patch("services.team_service.fetch_page_html", new_callable=AsyncMock)
    @patch("services.team_service.resolve_page", new_callable=AsyncMock)
    async def test_cache_hit_skips_request(self, mock_resolve, mock_fetch):
        mock_resolve.return_value = "Team_Spirit"
        from parsers import parse_team_page
        team = parse_team_page(SPIRIT_HTML, "Team_Spirit")
        set_cached("team:Team_Spirit", team.to_dict())

        result = await get_team("spirit")

        self.assertIsNotNone(result)
        self.assertTrue(result.from_cache)
        self.assertEqual(result.data.name, "Team Spirit")
        self.assertEqual(result.data.region, "CIS")
        mock_fetch.assert_not_awaited()

    @_skip_if_no_fixtures
    @patch("services.team_service.fetch_page_html", new_callable=AsyncMock)
    @patch("services.team_service.resolve_page", new_callable=AsyncMock)
    async def test_request_success_parses_and_caches(self, mock_resolve, mock_fetch):
        mock_resolve.return_value = "Team_Spirit"
        mock_fetch.return_value = SPIRIT_HTML

        from cache.file_cache import _cache_path
        p = _cache_path("team:Team_Spirit")
        if p.exists():
            p.unlink()

        result = await get_team("spirit")

        self.assertIsNotNone(result)
        self.assertFalse(result.from_cache)
        self.assertEqual(result.data.name, "Team Spirit")
        self.assertEqual(result.data.region, "CIS")
        self.assertEqual(result.data.created, "2015-12-06")
        self.assertIn("donk", result.data.roster_ids)
        self.assertIn("hally", [p.name for p in result.data.coaches])

        # 缓存已写入
        self.assertIsNotNone(get_cached("team:Team_Spirit", 7 * 24 * 3600))

    @_skip_if_no_fixtures
    @patch("services.team_service.fetch_page_html", new_callable=AsyncMock)
    @patch("services.team_service.resolve_page", new_callable=AsyncMock)
    async def test_request_fails_with_stale_cache(self, mock_resolve, mock_fetch):
        mock_resolve.return_value = "Team_Spirit"
        mock_fetch.return_value = None

        import json, time
        from cache.file_cache import _cache_path
        from parsers import parse_team_page
        path = _cache_path("team:Team_Spirit")
        path.parent.mkdir(parents=True, exist_ok=True)
        team = parse_team_page(SPIRIT_HTML, "Team_Spirit")
        path.write_text(json.dumps({
            "fetched_at": time.time() - 10 * 24 * 3600,
            "value": team.to_dict(),
        }, ensure_ascii=False), encoding="utf-8")

        result = await get_team("spirit")

        self.assertIsNotNone(result)
        self.assertTrue(result.stale)
        self.assertEqual(result.data.name, "Team Spirit")

    @patch("services.team_service.fetch_page_html", new_callable=AsyncMock)
    @patch("services.team_service.resolve_page", new_callable=AsyncMock)
    async def test_request_fails_no_cache_returns_none(self, mock_resolve, mock_fetch):
        mock_resolve.return_value = "Team_Spirit"
        mock_fetch.return_value = None

        from cache.file_cache import _cache_path
        p = _cache_path("team:Team_Spirit")
        if p.exists():
            p.unlink()

        result = await get_team("spirit")
        self.assertIsNone(result)


class TestServiceResultContract(unittest.IsolatedAsyncioTestCase):
    """验证 ServiceResult 的语义：formatter 依赖这几个标记做降级提示。"""

    @_skip_if_no_fixtures
    @patch("services.team_service.fetch_page_html", new_callable=AsyncMock)
    @patch("services.team_service.resolve_page", new_callable=AsyncMock)
    async def test_flags_are_mutually_consistent(self, mock_resolve, mock_fetch):
        mock_resolve.return_value = "Team_Spirit"
        mock_fetch.return_value = SPIRIT_HTML

        from cache.file_cache import _cache_path
        p = _cache_path("team:Team_Spirit")
        if p.exists():
            p.unlink()

        # 首次：请求成功，不是缓存
        r1 = await get_team("spirit")
        self.assertFalse(r1.from_cache)
        self.assertFalse(r1.stale)

        # 第二次：命中缓存
        r2 = await get_team("spirit")
        self.assertTrue(r2.from_cache)
        self.assertFalse(r2.stale)

        # 数据一致
        self.assertEqual(r1.data, r2.data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
