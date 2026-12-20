# tests/unit/test_living_service.py

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import unittest
from unittest.mock import AsyncMock, patch

from cache import memory_cache as mc
from maps.streamers import Streamer
from services.living_service import (
    LiveEntry,
    TTL_LIVING,
    get_living_status,
)


def _make_streamers():
    return [
        Streamer("玩机器", "douyu", "6657"),
        Streamer("冬瓜强", "douyu", "63136"),
        Streamer("CSGO赛事官方", "bilibili", "35"),
        Streamer("DANKING", "huya", "610742"),
        Streamer("无房间号主播", "bilibili", None),
    ]


class TestLiveEntry(unittest.TestCase):
    def test_construct(self):
        s = Streamer("玩机器", "douyu", "6657")
        e = LiveEntry(streamer=s, is_live=True)
        self.assertEqual(e.streamer.name, "玩机器")
        self.assertTrue(e.is_live)

    def test_default_not_live(self):
        s = Streamer("X", "douyu", "1")
        e = LiveEntry(streamer=s, is_live=False)
        self.assertFalse(e.is_live)


class TestGetLivingStatus(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        mc.clear()

    @patch("services.living_service.STREAMERS", _make_streamers())
    @patch("services.living_service.check_streamer", new_callable=AsyncMock)
    async def test_all_live(self, mock_check):
        mock_check.return_value = True
        entries = await get_living_status()

        self.assertEqual(len(entries), 5)
        live_names = [e.streamer.name for e in entries if e.is_live]
        self.assertEqual(
            live_names,
            ["玩机器", "冬瓜强", "CSGO赛事官方", "DANKING", "无房间号主播"],
        )

    @patch("services.living_service.STREAMERS", _make_streamers())
    @patch("services.living_service.check_streamer", new_callable=AsyncMock)
    async def test_none_live(self, mock_check):
        mock_check.return_value = False
        entries = await get_living_status()

        self.assertEqual(len(entries), 5)
        self.assertTrue(all(not e.is_live for e in entries))

    @patch("services.living_service.STREAMERS", _make_streamers())
    @patch("services.living_service.check_streamer", new_callable=AsyncMock)
    async def test_partial_live(self, mock_check):
        async def side_effect(platform, room_id):
            return (platform, room_id) in {("douyu", "6657"), ("huya", "610742")}

        mock_check.side_effect = side_effect
        entries = await get_living_status()

        live_names = [e.streamer.name for e in entries if e.is_live]
        self.assertEqual(live_names, ["玩机器", "DANKING"])

    @patch("services.living_service.STREAMERS", _make_streamers())
    @patch("services.living_service.check_streamer", new_callable=AsyncMock)
    async def test_single_platform_exception(self, mock_check):
        """单个平台抛异常，不影响其他主播"""
        async def side_effect(platform, room_id):
            if platform == "douyu":
                raise RuntimeError("douyu timeout")
            return platform == "bilibili"

        mock_check.side_effect = side_effect
        entries = await get_living_status()

        self.assertEqual(len(entries), 5)
        # 斗鱼两个都应为 False（异常被转成未直播）
        douyu = [e for e in entries if e.streamer.platform == "douyu"]
        self.assertTrue(all(not e.is_live for e in douyu))
        # B 站的那个应为 True
        bili = [e for e in entries if e.streamer.platform == "bilibili" and e.streamer.room_id]
        self.assertTrue(all(e.is_live for e in bili))

    @patch("services.living_service.STREAMERS", _make_streamers())
    @patch("services.living_service.check_streamer", new_callable=AsyncMock)
    async def test_none_room_id_returns_none_from_checker(self, mock_check):
        """room_id 为 None 时，check_streamer 应返回 None，对应 is_live=False"""
        async def side_effect(platform, room_id):
            if not room_id:
                return None
            return True

        mock_check.side_effect = side_effect
        entries = await get_living_status()

        no_room = [e for e in entries if e.streamer.room_id is None]
        self.assertEqual(len(no_room), 1)
        self.assertFalse(no_room[0].is_live)

    @patch("services.living_service.STREAMERS", _make_streamers())
    @patch("services.living_service.check_streamer", new_callable=AsyncMock)
    async def test_cache_hit_skips_request(self, mock_check):
        mock_check.return_value = True

        await get_living_status()
        await get_living_status()

        # 第一次调 5 次（每个主播一次），第二次命中缓存，不再调
        self.assertEqual(mock_check.await_count, 5)

    @patch("services.living_service.STREAMERS", _make_streamers())
    @patch("services.living_service.check_streamer", new_callable=AsyncMock)
    async def test_cache_expired_requeries(self, mock_check):
        mock_check.return_value = True

        await get_living_status()
        # 手动让缓存过期
        key = "living:status"
        fetched_at, value = mc._store[key]
        mc._store[key] = (fetched_at - TTL_LIVING - 10, value)

        await get_living_status()
        # 第二次应重新请求，总共 5 + 5 = 10
        self.assertEqual(mock_check.await_count, 10)

    @patch("services.living_service.STREAMERS", _make_streamers())
    @patch("services.living_service.check_streamer", new_callable=AsyncMock)
    async def test_cache_stores_entries(self, mock_check):
        mock_check.return_value = True
        await get_living_status()

        cached = mc.get_cached("living:status", TTL_LIVING)
        self.assertIsNotNone(cached)
        self.assertEqual(len(cached), 5)
        self.assertIsInstance(cached[0], LiveEntry)

    @patch("services.living_service.STREAMERS", [])
    @patch("services.living_service.check_streamer", new_callable=AsyncMock)
    async def test_empty_streamers(self, mock_check):
        entries = await get_living_status()
        self.assertEqual(entries, [])
        mock_check.assert_not_awaited()


if __name__ == "__main__":
    unittest.main(verbosity=2)