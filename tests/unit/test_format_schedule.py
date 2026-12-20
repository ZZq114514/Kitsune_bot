import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import unittest

from models import Match, MatchTeam
from plugins.tools import format_schedule


class TestFormatSchedule(unittest.TestCase):
    def _make_match(self, **overrides) -> Match:
        defaults = dict(
            id=1,
            status="upcoming",
            start_time="2026-12-13T10:50:00Z",
            best_of=3,
            tier="s",
            tournament_name="Test Tournament",
            teams=[
                MatchTeam(name="Team A", score=None, winner=False),
                MatchTeam(name="Team B", score=None, winner=False),
            ],
        )
        defaults.update(overrides)
        return Match(**defaults)

    def test_empty_matches(self):
        text = format_schedule([], "2026-12-17")
        self.assertIn("今日无 S 级赛事", text)
        self.assertIn("/living", text)
        self.assertIn("12-17", text)

    def test_upcoming_match(self):
        m = self._make_match()
        text = format_schedule([m], "2026-12-13")
        print("\n--- upcoming ---")
        print(text)
        self.assertIn("18:50", text)          # UTC 10:50 → 北京 18:50
        self.assertIn("Team A vs Team B", text)
        self.assertIn("BO3", text)
        self.assertIn("Test Tournament", text)
        self.assertIn("共 1 场", text)

    def test_finished_match(self):
        m = self._make_match(
            status="finished",
            teams=[
                MatchTeam(name="FURIA", score=3, winner=True),
                MatchTeam(name="Natus Vincere", score=1, winner=False),
            ],
        )
        text = format_schedule([m], "2026-12-13")
        print("\n--- finished ---")
        print(text)
        self.assertIn("✓", text)
        self.assertIn("FURIA 3-1", text)

    def test_live_match(self):
        m = self._make_match(
            status="live",
            teams=[
                MatchTeam(name="G2", score=1, winner=False),
                MatchTeam(name="Vitality", score=0, winner=False),
            ],
        )
        text = format_schedule([m], "2026-12-13")
        print("\n--- live ---")
        print(text)
        self.assertIn("🔴", text)
        self.assertIn("G2 1-0 Vitality", text)

    def test_ordering_live_upcoming_finished(self):
        matches = [
            self._make_match(id=1, status="finished", start_time="2026-12-13T06:00:00Z",
                             tournament_name="T1"),
            self._make_match(id=2, status="live", start_time="2026-12-13T08:00:00Z",
                             tournament_name="T2"),
            self._make_match(id=3, status="upcoming", start_time="2026-12-13T12:00:00Z",
                             tournament_name="T3"),
        ]
        text = format_schedule(matches, "2026-12-13")
        print("\n--- ordering ---")
        print(text)

        idx_live = text.find("T2")
        idx_upcoming = text.find("T3")
        idx_finished = text.find("T1")
        self.assertLess(idx_live, idx_upcoming)
        self.assertLess(idx_upcoming, idx_finished)

    def test_long_team_name_truncated(self):
        m = self._make_match(
            status="finished",
            teams=[
                MatchTeam(name="Natus Vincere", score=2, winner=True),
                MatchTeam(name="Very Long Team Name Here", score=1, winner=False),
            ],
        )
        text = format_schedule([m], "2026-12-13")
        print("\n--- long names ---")
        print(text)
        self.assertIn("…", text)

    def test_cross_day_time(self):
        """UTC 20:00 → 北京次日 04:00"""
        m = self._make_match(start_time="2026-12-13T20:00:00Z")
        text = format_schedule([m], "2026-12-13")
        print("\n--- cross day ---")
        print(text)
        self.assertIn("次日 04:00", text)

    def test_real_major_fixture(self):
        """用 2026-12-13 Major 决赛日的两场比赛验证完整输出"""
        matches = [
            Match(
                id=134472, status="finished",
                start_time="2026-12-13T10:50:00Z", best_of=5, tier="s",
                tournament_name="PGL Major Singapore 2026",
                teams=[
                    MatchTeam(name="FURIA", score=3, winner=True),
                    MatchTeam(name="Natus Vincere", score=1, winner=False),
                ],
            ),
            Match(
                id=134471, status="finished",
                start_time="2026-12-13T06:30:00Z", best_of=3, tier="s",
                tournament_name="PGL Major Singapore 2026",
                teams=[
                    MatchTeam(name="1w Team", score=1, winner=False),
                    MatchTeam(name="G2", score=2, winner=True),
                ],
            ),
        ]
        text = format_schedule(matches, "2026-12-13")
        print("\n=== 真实 Major 决赛日输出 ===")
        print(text)

        self.assertIn("PGL Major Singapore 2026", text)
        self.assertIn("FURIA 3-1", text)
        self.assertIn("1w Team 1-2 G2", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)