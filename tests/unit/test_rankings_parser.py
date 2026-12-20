import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import unittest

from parsers.ranking_parser import parse_rankings_page
from models import Ranking, RankingBoard

FIXTURE = PROJECT_ROOT / "tests" / "fixtures" / "liquipedia" / "Valve_Regional_Standings.html"


class TestRankingsParser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not FIXTURE.exists():
            raise unittest.SkipTest(f"fixture 不存在: {FIXTURE}")
        cls.html = FIXTURE.read_text(encoding="utf-8")
        cls.boards = parse_rankings_page(cls.html)
        cls.by_region = {b.region: b for b in cls.boards}

    def test_four_boards(self):
        self.assertEqual(
            set(self.by_region.keys()),
            {"global", "europe", "americas", "asia"},
        )

    def test_global_board(self):
        b = self.by_region["global"]
        self.assertEqual(b.entries[0].rank, 1)
        self.assertEqual(b.entries[0].team_name, "MOUZ")
        self.assertEqual(b.entries[0].region, "EU")
        self.assertIsNone(b.entries[0].global_rank)
        self.assertEqual(b.updated_at, "2026-12-07")

    def test_europe_board(self):
        b = self.by_region["europe"]
        self.assertEqual(b.entries[0].team_name, "MOUZ")
        self.assertEqual(b.entries[0].global_rank, 1)

    def test_americas_board(self):
        b = self.by_region["americas"]
        self.assertEqual(b.entries[0].team_name, "FURIA")
        self.assertEqual(b.entries[0].global_rank, 2)

    def test_asia_board(self):
        b = self.by_region["asia"]
        self.assertEqual(b.entries[0].team_name, "The MongolZ")
        self.assertEqual(b.entries[0].global_rank, 9)

    def test_major_slots_injected(self):
        self.assertEqual(self.by_region["europe"].major_slots, 20)
        self.assertEqual(self.by_region["americas"].major_slots, 8)
        self.assertEqual(self.by_region["asia"].major_slots, 4)
        self.assertEqual(self.by_region["global"].major_slots, 0)

    def test_entry_counts(self):
        self.assertEqual(len(self.by_region["global"].entries), 371)
        self.assertEqual(len(self.by_region["europe"].entries), 239)
        self.assertEqual(len(self.by_region["americas"].entries), 89)
        self.assertEqual(len(self.by_region["asia"].entries), 43)

    def test_roundtrip(self):
        for b in self.boards:
            self.assertEqual(RankingBoard.from_dict(b.to_dict()), b)

    def test_empty_html(self):
        self.assertEqual(parse_rankings_page(""), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)