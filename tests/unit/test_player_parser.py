# tests/unit/test_player_parser.py

"""选手页解析器单元测试：日期/角色归一化 + 真实 Donk fixture 回归。

用法：
    python -m unittest tests.unit.test_player_parser -v
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

import unittest

from parsers import parse_player_page
from parsers._utils import normalize_birth_date, split_roles
from models import Player

FIXTURE = PROJECT_ROOT / "tests" / "fixtures" / "liquipedia" / "Donk.html"


class TestNormalizeBirthData(unittest.TestCase):
    def test_with_age_suffix(self):
        self.assertEqual(
            normalize_birth_date("January 25, 2007 (age 19)"),
            "2007-01-25",
        )

    def test_with_nbsp_age(self):
        """Donk 页面的实际值含不间断空格 \xa0"""
        self.assertEqual(
            normalize_birth_date("January 25, 2007 (age\xa019)"),
            "2007-01-25",
        )

    def test_already_iso(self):
        self.assertEqual(normalize_birth_date("2007-01-25"), "2007-01-25")

    def test_day_month_year(self):
        self.assertEqual(normalize_birth_date("25 January 2007"), "2007-01-25")

    def test_abbreviated_month(self):
        self.assertEqual(normalize_birth_date("Jan 25, 2007"), "2007-01-25")

    def test_invalid_returns_empty(self):
        self.assertEqual(normalize_birth_date("not-a-date"), "")
        self.assertEqual(normalize_birth_date("2007"), "")

    def test_empty_returns_empty(self):
        self.assertEqual(normalize_birth_date(""), "")
        self.assertEqual(normalize_birth_date(None), "")


class TestSplitRoles(unittest.TestCase):
    def test_single(self):
        self.assertEqual(split_roles("Entry"), ["entry"])

    def test_multiple_comma(self):
        self.assertEqual(split_roles("Rifler, IGL"), ["rifler", "igl"])

    def test_multiple_slash(self):
        self.assertEqual(split_roles("AWPer/IGL"), ["awper", "igl"])

    def test_empty(self):
        self.assertEqual(split_roles(""), [])


class TestParsePlayerPageRealFixture(unittest.TestCase):
    """用真实的 Donk.html fixture 做回归测试。"""

    @classmethod
    def setUpClass(cls):
        if not FIXTURE.exists():
            raise unittest.SkipTest(f"fixture 不存在: {FIXTURE}")
        cls.html = FIXTURE.read_text(encoding="utf-8")

    def test_parse_donk_full(self):
        p = parse_player_page(self.html, "Donk")
        self.assertIsNotNone(p)

        self.assertEqual(p.id, "Donk")
        self.assertEqual(p.name, "Данил Крышковец")   # 原名优先，面向中文社群
        self.assertEqual(p.romanized_name, "Danil Kryshkovets")
        self.assertEqual(p.country_or_district, "Russia")
        self.assertEqual(p.birth_date, "2007-01-25")
        self.assertEqual(p.status, "Active")
        self.assertEqual(p.team, "Team Spirit")
        self.assertEqual(p.roles, ["entry"])

    def test_age_derived(self):
        p = parse_player_page(self.html, "Donk")
        # 2007-01-25 出生，2026-12-10 时已过生日，年龄 = 19
        self.assertEqual(p.age, 19)

    def test_roundtrip(self):
        p = parse_player_page(self.html, "Donk")
        self.assertEqual(Player.from_dict(p.to_dict()), p)

    def test_countries_single(self):
        """单国籍：countries 只有一个元素，旧字段读到同一个值。"""
        p = parse_player_page(self.html, "Donk")
        self.assertEqual(p.countries, ["Russia"])
        self.assertEqual(p.country_or_district, "Russia")

    def test_id_comes_from_page_name_not_infobox(self):
        """Player.id 必须来自 page_name，不是从 Infobox 提取"""
        p1 = parse_player_page(self.html, "Donk")
        p2 = parse_player_page(self.html, "SomeAlias")
        self.assertEqual(p1.id, "Donk")
        self.assertEqual(p2.id, "SomeAlias")


class TestParsePlayerPageMinimal(unittest.TestCase):
    """用最小 HTML 构造，测试 parser 的容错能力。"""

    MINIMAL_HTML = """
    <div class="fo-nttax-infobox">
        <div class="infobox-description">Romanized Name:</div>
        <div>Test Player</div>
        <div class="infobox-description">Nationality:</div>
        <div>China</div>
    </div>
    """

    def test_minimal_fields(self):
        p = parse_player_page(self.MINIMAL_HTML, "Test")
        self.assertIsNotNone(p)
        self.assertEqual(p.id, "Test")
        self.assertEqual(p.name, "Test Player")
        self.assertEqual(p.country_or_district, "China")
        self.assertEqual(p.birth_date, "")
        self.assertEqual(p.status, "")
        self.assertEqual(p.team, "")
        self.assertEqual(p.roles, [])
        self.assertIsNone(p.age)

    def test_fallback_to_romanized_when_no_name(self):
        """没有原名时退回罗马音，此时两个字段相同。"""
        html = """
        <div class="fo-nttax-infobox">
            <div class="infobox-description">Romanized Name:</div>
            <div>Danil Kryshkovets</div>
        </div>
        """
        p = parse_player_page(html, "Donk")
        self.assertEqual(p.name, "Danil Kryshkovets")
        self.assertEqual(p.romanized_name, "Danil Kryshkovets")

    def test_native_name_preferred_over_romanized(self):
        """面向中文社群：原名优先，罗马音另存一份用来补括号。"""
        html = """
        <div class="fo-nttax-infobox">
            <div class="infobox-description">Name:</div>
            <div>Данил Крышковец</div>
            <div class="infobox-description">Romanized Name:</div>
            <div>Danil Kryshkovets</div>
        </div>
        """
        p = parse_player_page(html, "Donk")
        self.assertEqual(p.name, "Данил Крышковец")
        self.assertEqual(p.romanized_name, "Danil Kryshkovets")


class TestParsePlayerPageDualNationality(unittest.TestCase):
    """双国籍：Liquipedia 用 |country= + |country2=，渲染成同一行两个国旗链接。"""

    DUAL_HTML = """
    <div class="fo-nttax-infobox">
        <div class="infobox-description">Romanized Name:</div>
        <div>Bogdan Goncharov</div>
        <div class="infobox-description">Nationality:</div>
        <div>
            <span class="flag"><a href="/counterstrike/Category:Russia" title="Russia">
                <img alt="Russia"/></a></span>
            <a href="/counterstrike/Category:Russia" title="Category:Russia">Russia</a>
            <br/>
            <span class="flag"><a href="/counterstrike/Category:Ukraine" title="Ukraine">
                <img alt="Ukraine"/></a></span>
            <a href="/counterstrike/Category:Ukraine" title="Category:Ukraine">Ukraine</a>
        </div>
    </div>
    """

    def test_extracts_both_countries_in_order(self):
        p = parse_player_page(self.DUAL_HTML, "BodyaN")
        self.assertIsNotNone(p)
        self.assertEqual(p.countries, ["Russia", "Ukraine"])
        self.assertEqual(p.country_or_district, "Russia")   # 主国籍 = 第一个

    def test_single_country_has_no_duplicate(self):
        """国旗链接和文字链接指向同一个分类，不能重复计入。"""
        html = """
        <div class="fo-nttax-infobox">
            <div class="infobox-description">Nationality:</div>
            <div>
                <span class="flag"><a href="/counterstrike/Category:Iraq" title="Iraq">
                    <img alt="Iraq"/></a></span>
                <a href="/counterstrike/Category:Iraq" title="Category:Iraq">Iraq</a>
            </div>
        </div>
        """
        p = parse_player_page(html, "Bibu")
        self.assertEqual(p.countries, ["Iraq"])

    def test_plain_text_fallback(self):
        """没有国旗链接时按逗号兜底切分（不按空格切，避免拆坏 United States）。"""
        html = """
        <div class="fo-nttax-infobox">
            <div class="infobox-description">Nationality:</div>
            <div>United States, Canada</div>
        </div>
        """
        p = parse_player_page(html, "Test")
        self.assertEqual(p.countries, ["United States", "Canada"])


class TestParsePlayerPageFailure(unittest.TestCase):
    """失败路径：应该返回 None，不抛异常。"""

    def test_empty_html(self):
        self.assertIsNone(parse_player_page("", "Donk"))

    def test_none_html(self):
        self.assertIsNone(parse_player_page(None, "Donk"))

    def test_empty_page_name(self):
        html = '<div class="fo-nttax-infobox"></div>'
        self.assertIsNone(parse_player_page(html, ""))

    def test_missing_infobox(self):
        self.assertIsNone(parse_player_page("<html><body>hi</body></html>", "X"))

    def test_malformed_html(self):
        """BeautifulSoup 能处理损坏的 HTML，但不该崩溃"""
        result = parse_player_page("<div class=", "X")
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main(verbosity=2)
