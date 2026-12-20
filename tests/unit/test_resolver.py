# tests/unit/test_resolver.py

"""resolver 层单元测试：单个页面名的挑选规则（/战队 走这条路）。

消歧路径（候选列表）的测试在 test_ambiguity.py。
"""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

import unittest

from cache.file_cache import _cache_path
from resolvers.liquipedia_resolver import _pick_best, resolve_page

# 会被读写的缓存键，每个用例前清一遍
_CACHE_KEYS = ("resolve:team:spirit", "resolve:player:spirit", "resolve:team:tyloo")


def _drop_cache(*keys: str) -> None:
    for key in keys:
        path = _cache_path(key)
        if path.exists():
            path.unlink()


class TestResolvePage(unittest.TestCase):
    def setUp(self) -> None:
        _drop_cache(*_CACHE_KEYS)

    def test_pick_best_prefers_team_page(self):
        """team 查询优先 "Team {query}"：spirit → Team Spirit，而不是选手页 Spirit。"""
        results = [{"title": "Spirit"}, {"title": "Team Spirit"}, {"title": "Spirit/Results"}]
        self.assertEqual(_pick_best("spirit", results, "team"), "Team Spirit")

    def test_pick_best_player_penalises_team_pages(self):
        """player 查询反之：Team 开头的页面要扣分。"""
        results = [{"title": "Team Zero"}, {"title": "Zero"}]
        self.assertEqual(_pick_best("zero", results, "player"), "Zero")

    def test_pick_best_returns_none_for_irrelevant(self):
        """无关页面（分数 ≤ 0）不应该被选中。"""
        self.assertIsNone(
            _pick_best("zero", [{"title": "List of player hardware"}], "player")
        )


class TestResolvePageAsync(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        _drop_cache(*_CACHE_KEYS)

    async def test_team_query_uses_team_page(self):
        """回归：resolve_page 不能退化成"评分最高的页面"。"""
        results = [{"title": "Spirit"}, {"title": "Team Spirit"}]
        with patch(
            "resolvers.liquipedia_resolver.search_page", new_callable=AsyncMock
        ) as mock_search:
            mock_search.return_value = results

            title = await resolve_page("spirit", "team")

        self.assertEqual(title, "Team Spirit")

    async def test_alias_short_circuits(self):
        """别名表命中时不再发请求。"""
        with patch(
            "resolvers.liquipedia_resolver.search_page", new_callable=AsyncMock
        ) as mock_search:
            title = await resolve_page("navi", "team")

        self.assertEqual(title, "Natus_Vincere")
        mock_search.assert_not_awaited()

    async def test_search_failure_returns_none(self):
        with patch(
            "resolvers.liquipedia_resolver.search_page", new_callable=AsyncMock
        ) as mock_search:
            mock_search.return_value = None

            self.assertIsNone(await resolve_page("asdfgh", "team"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
