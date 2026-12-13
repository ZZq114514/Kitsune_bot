# tests/unit/test_tools.py

"""格式化层单元测试：模型 → QQ 回复文本。"""

import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

import unittest

from models import Player
from plugins.tools import format_data_age, format_player, with_freshness
from services.result import ServiceResult


class TestFormatDataAge(unittest.TestCase):
    """数据新鲜度：让用户知道手里的数据有多旧。"""

    NOW = 1_700_000_000.0

    def test_none_means_just_fetched(self):
        self.assertEqual(format_data_age(None, now=self.NOW), "")

    def test_seconds(self):
        self.assertEqual(format_data_age(self.NOW - 5, now=self.NOW), "刚刚")

    def test_minutes(self):
        self.assertEqual(format_data_age(self.NOW - 35 * 60, now=self.NOW), "35 分钟前")

    def test_hours(self):
        self.assertEqual(format_data_age(self.NOW - 3 * 3600, now=self.NOW), "3 小时前")

    def test_days(self):
        self.assertEqual(format_data_age(self.NOW - 2 * 86400, now=self.NOW), "2 天前")

    def test_future_timestamp_clamped(self):
        """时钟回拨也不该出现 "-3 小时前"。"""
        self.assertEqual(format_data_age(self.NOW + 60, now=self.NOW), "刚刚")


class TestWithFreshness(unittest.TestCase):
    def test_cache_hit_shows_age(self):
        text = with_freshness("👤 Donk", ServiceResult(
            data=None, from_cache=True, fetched_at=time.time() - 2 * 3600,
        ))
        self.assertIn("🕒 数据更新于 2 小时前", text)

    def test_cache_hit_just_now(self):
        text = with_freshness("👤 Donk", ServiceResult(
            data=None, from_cache=True, fetched_at=time.time(),
        ))
        self.assertIn("🕒 数据刚刚更新", text)

    def test_fresh_fetch_has_no_age_line(self):
        text = with_freshness("👤 Donk", ServiceResult(data=None))
        self.assertNotIn("🕒", text)
        self.assertNotIn("⚠️", text)

    def test_stale_merges_age_into_warning(self):
        text = with_freshness("👤 Donk", ServiceResult(
            data=None, from_cache=True, stale=True,
            fetched_at=time.time() - 2 * 86400,
        ))
        self.assertIn("⚠️ 当前为缓存数据（2 天前），可能不是最新", text)
        self.assertNotIn("🕒", text)


class TestFormatPlayerName(unittest.TestCase):
    """真名：原名优先，罗马音不同时补在括号里。"""

    def test_name_with_romanized(self):
        text = format_player(Player(
            id="Donk",
            name="Данил Крышковец",
            romanized_name="Danil Kryshkovets",
        ))
        self.assertIn("真名：Данил Крышковец（Danil Kryshkovets）", text)

    def test_chinese_name_with_romanized(self):
        text = format_player(Player(
            id="Zero (Su Jingshen)",
            name="苏景深",
            romanized_name="Su Jingshen",
        ))
        self.assertIn("真名：苏景深（Su Jingshen）", text)

    def test_no_duplicate_when_identical(self):
        """没有原名、两边相同时不要出现 "Danil（Danil）"。"""
        text = format_player(Player(
            id="Donk",
            name="Danil Kryshkovets",
            romanized_name="Danil Kryshkovets",
        ))
        self.assertIn("真名：Danil Kryshkovets", text)
        self.assertNotIn("（Danil Kryshkovets）", text)

    def test_without_romanized(self):
        text = format_player(Player(id="Zero", name="Zero"))
        self.assertIn("真名：Zero", text)


class TestFormatPlayerCountry(unittest.TestCase):
    def test_dual_nationality(self):
        text = format_player(Player(
            id="BodyaN",
            name="Bogdan Goncharov",
            countries=["Russia", "Ukraine"],
        ))
        self.assertIn("籍贯：俄罗斯 / 乌克兰", text)

    def test_unknown_country_kept_as_is(self):
        text = format_player(Player(id="X", countries=["Atlantis"]))
        self.assertIn("籍贯：Atlantis", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
