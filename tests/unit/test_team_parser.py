# tests/unit/test_team_parser.py

"""战队页解析器单元测试：真实 Team_Spirit fixture 回归。

用法：
    python -m unittest tests.unit.test_team_parser -v
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

import unittest

from parsers import parse_team_page
from models import Team

FIXTURE = PROJECT_ROOT / "tests" / "fixtures" / "liquipedia" / "Team_Spirit.html"


class TestLiquipediaTeamParser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not FIXTURE.exists():
            raise unittest.SkipTest(f"fixture 不存在: {FIXTURE}")
        cls.html = FIXTURE.read_text(encoding="utf-8")

    def test_parse_team_spirit(self):
        t = parse_team_page(self.html, "Team_Spirit")
        self.assertIsNotNone(t)
        self.assertEqual(t.name, "Team Spirit")
        self.assertEqual(t.region, "CIS")
        self.assertEqual(t.created, "2015-12-06")

    def test_coaches_two_people(self):
        t = parse_team_page(self.html, "Team_Spirit")
        names = [p.name for p in t.coaches]
        self.assertIn("hally", names)
        self.assertIn("S0tF1k", names)
        self.assertEqual(len(names), 2)

    def test_igl(self):
        t = parse_team_page(self.html, "Team_Spirit")
        self.assertEqual([p.name for p in t.igl], ["magixx"])

    def test_ceo_and_manager(self):
        t = parse_team_page(self.html, "Team_Spirit")
        self.assertEqual([p.name for p in t.ceo], ["Nikita Chukalin"])
        self.assertEqual([p.name for p in t.manager], ["Vladislav Drozdov"])

    def test_analysts(self):
        t = parse_team_page(self.html, "Team_Spirit")
        self.assertEqual([p.name for p in t.analysts], ["clife"])

    def test_roster_contains_key_players(self):
        t = parse_team_page(self.html, "Team_Spirit")
        self.assertIn("magixx", t.roster_ids)
        self.assertIn("donk", t.roster_ids)
        self.assertGreaterEqual(len(t.roster), 5)

    def test_roster_role_is_empty(self):
        """Liquipedia 战队页阵容表格不提供角色，role 应为空"""
        t = parse_team_page(self.html, "Team_Spirit")
        for m in t.roster:
            self.assertEqual(m.role, "")

    def test_roundtrip(self):
        t = parse_team_page(self.html, "Team_Spirit")
        self.assertEqual(Team.from_dict(t.to_dict()), t)

    def test_empty_html(self):
        self.assertIsNone(parse_team_page("", "Team_Spirit"))

    def test_empty_page_name(self):
        self.assertIsNone(parse_team_page(self.html, ""))

    def test_missing_infobox(self):
        self.assertIsNone(parse_team_page("<html></html>", "X"))

    def test_roster_excludes_coach(self):
        """教练行不应出现在 roster 里，教练信息在 Team.coaches"""
        t = parse_team_page(self.html, "Team_Spirit")
        roles = [m.role for m in t.roster]
        self.assertNotIn("Coach", roles)
        # 教练在 coaches 字段里，不在 roster 里
        coach_names = [p.name for p in t.coaches]
        self.assertIn("hally", coach_names)
        self.assertIn("S0tF1k", coach_names)

    def test_roster_players_have_empty_role(self):
        """当前 fixture 下，选手行的 role 列为空"""
        t = parse_team_page(self.html, "Team_Spirit")
        for m in t.roster:
            self.assertEqual(m.role, "", f"{m.id} 的 role 应为空，实际为 {m.role!r}")

    def test_roster_count(self):
        """过滤教练行后，roster 应该只剩选手"""
        t = parse_team_page(self.html, "Team_Spirit")
        self.assertEqual(len(t.roster), 5)   # 表格 6 行，去掉 1 个教练


if __name__ == "__main__":
    unittest.main(verbosity=2)
