# tests/unit/test_schedule_service.py

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import unittest
from unittest.mock import AsyncMock, patch

from cache import memory_cache as mc
from services.schedule_service import get_schedule


SAMPLE_DATA = {
    "matches": [
        {
            "id": 134472,
            "status": "finished",
            "start_time": "2026-12-13T10:50:00Z",
            "best_of": 5,
            "tier": "s",
            "tournament": {"name": "PGL Major Singapore 2026"},
            "teams": [
                {"name": "FURIA", "score": 3, "winner": True},
                {"name": "Natus Vincere", "score": 1, "winner": False},
            ],
        },
    ]
}


class TestScheduleService(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        mc.clear()

    @patch("services.schedule_service.fetch_matches", new_callable=AsyncMock)
    async def test_cache_hit_skips_request(self, mock_fetch):
        mock_fetch.return_value = SAMPLE_DATA
        await get_schedule("2026-12-13")
        await get_schedule("2026-12-13")
        mock_fetch.assert_awaited_once()

    @patch("services.schedule_service.fetch_matches", new_callable=AsyncMock)
    async def test_request_success_returns_not_stale(self, mock_fetch):
        mock_fetch.return_value = SAMPLE_DATA
        result = await get_schedule("2026-12-13")
        self.assertIsNotNone(result)
        self.assertFalse(result.stale)
        self.assertEqual(len(result.matches), 1)
        self.assertEqual(result.matches[0].teams[0].name, "FURIA")

    @patch("services.schedule_service.fetch_matches", new_callable=AsyncMock)
    async def test_empty_result_cached(self, mock_fetch):
        mock_fetch.return_value = {"matches": []}
        await get_schedule("2026-12-17")
        result = await get_schedule("2026-12-17")
        self.assertIsNotNone(result)
        self.assertEqual(result.matches, [])
        self.assertFalse(result.stale)
        mock_fetch.assert_awaited_once()

    @patch("services.schedule_service.fetch_matches", new_callable=AsyncMock)
    async def test_fetch_fail_no_cache_returns_none(self, mock_fetch):
        mock_fetch.return_value = None
        result = await get_schedule("2026-12-18")
        self.assertIsNone(result)

    @patch("services.schedule_service.fetch_matches", new_callable=AsyncMock)
    async def test_fetch_fail_with_stale_cache(self, mock_fetch):
        # 先正常请求写缓存
        mock_fetch.return_value = SAMPLE_DATA
        await get_schedule("2026-12-13")

        # 让缓存过期
        for k in list(mc._store):
            t, v = mc._store[k]
            mc._store[k] = (t - 4000, v)

        # 请求失败，应读到过期缓存
        mock_fetch.return_value = None
        result = await get_schedule("2026-12-13")
        self.assertIsNotNone(result)
        self.assertTrue(result.stale)
        self.assertEqual(len(result.matches), 1)

    @patch("services.schedule_service.fetch_matches", new_callable=AsyncMock)
    async def test_different_dates_independent(self, mock_fetch):
        mock_fetch.return_value = SAMPLE_DATA
        await get_schedule("2026-12-13")
        await get_schedule("2026-12-14")
        self.assertEqual(mock_fetch.await_count, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)