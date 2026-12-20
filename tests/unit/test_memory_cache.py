# tests/unit/test_memory_cache.py

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import unittest
from unittest.mock import patch

from cache import memory_cache as mc


class TestMemoryCache(unittest.TestCase):
    def setUp(self):
        mc.clear()

    def test_set_and_get(self):
        mc.set_cached("k", "v")
        self.assertEqual(mc.get_cached("k", 3600), "v")

    def test_missing_key_returns_none(self):
        self.assertIsNone(mc.get_cached("nope", 3600))
        self.assertIsNone(mc.get_cached_ignore_ttl("nope"))

    def test_ttl_expired_returns_none(self):
        mc.set_cached("k", "v")
        # 把时间戳往前调，模拟 TTL 过期
        fetched_at, value = mc._store["k"]
        mc._store["k"] = (fetched_at - 100, value)
        self.assertIsNone(mc.get_cached("k", 30))

    def test_ttl_not_expired(self):
        mc.set_cached("k", "v")
        self.assertEqual(mc.get_cached("k", 3600), "v")

    def test_ignore_ttl_returns_expired_data(self):
        mc.set_cached("k", "v")
        fetched_at, value = mc._store["k"]
        mc._store["k"] = (fetched_at - 100, value)
        self.assertIsNone(mc.get_cached("k", 30))          # 正常查询过期
        self.assertEqual(mc.get_cached_ignore_ttl("k"), "v")  # 降级能读到

    def test_empty_list_is_valid_cache(self):
        """空结果也要能缓存：[] is not None 为 True"""
        mc.set_cached("schedule:s:2026-12-17", [])
        result = mc.get_cached("schedule:s:2026-12-17", 1800)
        self.assertIsNotNone(result)
        self.assertEqual(result, [])

    def test_overwrite(self):
        mc.set_cached("k", "old")
        mc.set_cached("k", "new")
        self.assertEqual(mc.get_cached("k", 3600), "new")

    def test_clear(self):
        mc.set_cached("a", 1)
        mc.set_cached("b", 2)
        mc.clear()
        self.assertIsNone(mc.get_cached("a", 3600))
        self.assertIsNone(mc.get_cached("b", 3600))

    def test_cleanup_expired(self):
        mc.set_cached("old", 1)
        mc.set_cached("new", 2)
        # 把 old 的时间往前调，超过 max_age
        fetched_at, value = mc._store["old"]
        mc._store["old"] = (fetched_at - 90000, value)

        removed = mc.cleanup_expired(max_age=86400)
        self.assertEqual(removed, 1)
        self.assertIsNone(mc.get_cached_ignore_ttl("old"))
        self.assertEqual(mc.get_cached("new", 3600), 2)

    @patch("cache.memory_cache.time.time")
    def test_ttl_boundary(self, mock_time):
        mock_time.return_value = 1000.0
        mc.set_cached("k", "v")

        # 恰好等于 TTL：没过期
        mock_time.return_value = 1000.0 + 60
        self.assertEqual(mc.get_cached("k", 60), "v")

        # 超过 TTL 1 秒：过期
        mock_time.return_value = 1000.0 + 61
        self.assertIsNone(mc.get_cached("k", 60))


if __name__ == "__main__":
    unittest.main(verbosity=2)