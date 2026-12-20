"""
赛程模块已完成的三个层测试：模型 → 解析 → 请求。

运行：
    python tests/unit/test_schedule_layers.py

请求层测试需要环境变量 CRAWLORA_API_KEY，未设置时自动 skip。
"""

import sys
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import unittest

from models import Match, MatchTeam
from parsers.match_parser import parse_matches


# ---------- 真实样本：2026-12-13 Major 决赛日，tier=s，finished,defwin ----------

SAMPLE_DATA = {
    "total": 2,
    "offset": 0,
    "limit": 20,
    "count": 2,
    "has_more": False,
    "matches": [
        {
            "id": 134472,
            "slug": "natus-vincere-vs-furia-13-12-2026",
            "game": "cs2",
            "status": "finished",
            "best_of": 5,
            "tier": "s",
            "start_time": "2026-12-13T10:50:00Z",
            "end_time": "2026-12-13T14:48:13Z",
            "teams": [
                {"id": 648, "name": "FURIA", "rank": 2, "score": 3, "winner": True},
                {"id": 787, "name": "Natus Vincere", "rank": 7, "score": 1, "winner": False},
            ],
            "tournament": {
                "id": 4226,
                "slug": "pgl-major-singapore-2026",
                "name": "PGL Major Singapore 2026",
                "tier": "s",
                "prize_usd": 1170000,
            },
        },
        {
            "id": 134471,
            "slug": "g2-vs-1w-team-13-12-2026",
            "game": "cs2",
            "status": "finished",
            "best_of": 3,
            "tier": "s",
            "start_time": "2026-12-13T06:30:00Z",
            "teams": [
                {"id": 238, "name": "1w Team", "rank": 13, "score": 1, "winner": False},
                {"id": 793, "name": "G2", "rank": 11, "score": 2, "winner": True},
            ],
            "tournament": {
                "id": 4226,
                "name": "PGL Major Singapore 2026",
            },
        },
    ],
}


# ---------- TestMatchModel ----------

class TestMatchTeam(unittest.TestCase):
    def test_construct(self):
        t = MatchTeam(name="FURIA", score=3, winner=True)
        self.assertEqual(t.name, "FURIA")
        self.assertEqual(t.score, 3)
        self.assertTrue(t.winner)

    def test_score_none(self):
        """upcoming 时 score 可能是 None"""
        t = MatchTeam(name="G2", score=None, winner=False)
        self.assertIsNone(t.score)

    def test_roundtrip(self):
        t = MatchTeam(name="FURIA", score=3, winner=True)
        self.assertEqual(MatchTeam.from_dict(t.to_dict()), t)

    def test_from_dict_missing(self):
        t = MatchTeam.from_dict({"name": "X"})
        self.assertEqual(t.name, "X")
        self.assertIsNone(t.score)
        self.assertFalse(t.winner)


class TestMatch(unittest.TestCase):
    def _make(self) -> Match:
        return Match(
            id=134472,
            status="finished",
            start_time="2026-12-13T10:50:00Z",
            best_of=5,
            tier="s",
            tournament_name="PGL Major Singapore 2026",
            teams=[
                MatchTeam(name="FURIA", score=3, winner=True),
                MatchTeam(name="Natus Vincere", score=1, winner=False),
            ],
        )

    def test_construct(self):
        m = self._make()
        self.assertEqual(m.id, 134472)
        self.assertEqual(m.status, "finished")
        self.assertEqual(m.best_of, 5)
        self.assertEqual(m.tournament_name, "PGL Major Singapore 2026")
        self.assertEqual(len(m.teams), 2)
        self.assertEqual(m.teams[0].name, "FURIA")

    def test_roundtrip(self):
        m = self._make()
        self.assertEqual(Match.from_dict(m.to_dict()), m)

    def test_teams_nested_are_instances(self):
        restored = Match.from_dict(self._make().to_dict())
        self.assertIsInstance(restored.teams[0], MatchTeam)

    def test_from_dict_missing(self):
        m = Match.from_dict({"id": 1})
        self.assertEqual(m.id, 1)
        self.assertEqual(m.teams, [])
        self.assertEqual(m.tournament_name, "")

    def test_default_teams_not_shared(self):
        m1, m2 = Match(id=1, status="upcoming", start_time=""), Match(id=2, status="upcoming", start_time="")
        m1.teams.append(MatchTeam(name="X"))
        self.assertEqual(m2.teams, [])


# ---------- TestMatchParser ----------

class TestMatchParser(unittest.TestCase):
    def setUp(self):
        self.matches = parse_matches(SAMPLE_DATA)

    def test_count(self):
        self.assertEqual(len(self.matches), 2)

    def test_first_match_fields(self):
        m = self.matches[0]
        self.assertIsInstance(m, Match)
        self.assertEqual(m.id, 134472)
        self.assertEqual(m.status, "finished")
        self.assertEqual(m.start_time, "2026-12-13T10:50:00Z")
        self.assertEqual(m.best_of, 5)
        self.assertEqual(m.tier, "s")
        self.assertEqual(m.tournament_name, "PGL Major Singapore 2026")

    def test_first_match_teams(self):
        m = self.matches[0]
        self.assertEqual(len(m.teams), 2)
        self.assertEqual(m.teams[0].name, "FURIA")
        self.assertEqual(m.teams[0].score, 3)
        self.assertTrue(m.teams[0].winner)
        self.assertEqual(m.teams[1].name, "Natus Vincere")
        self.assertFalse(m.teams[1].winner)

    def test_second_match_teams_order(self):
        """teams 顺序不固定，1w Team 在前、G2 在后"""
        m = self.matches[1]
        self.assertEqual(m.teams[0].name, "1w Team")
        self.assertEqual(m.teams[0].score, 1)
        self.assertEqual(m.teams[1].name, "G2")
        self.assertEqual(m.teams[1].score, 2)

    def test_tournament_name_extracted(self):
        for m in self.matches:
            self.assertEqual(m.tournament_name, "PGL Major Singapore 2026")

    def test_empty_matches(self):
        self.assertEqual(parse_matches({"matches": []}), [])

    def test_missing_matches_key(self):
        self.assertEqual(parse_matches({}), [])

    def test_none_data(self):
        self.assertEqual(parse_matches(None), [])

    def test_match_without_teams_skipped(self):
        data = {"matches": [{"id": 1, "status": "upcoming", "start_time": "x", "teams": []}]}
        self.assertEqual(parse_matches(data), [])

    def test_match_with_single_team_skipped(self):
        data = {"matches": [{
            "id": 1, "status": "upcoming", "start_time": "x",
            "teams": [{"name": "A", "score": None, "winner": False}],
        }]}
        self.assertEqual(parse_matches(data), [])

    def test_roundtrip_parsed_matches(self):
        for m in self.matches:
            self.assertEqual(Match.from_dict(m.to_dict()), m)


# ---------- TestCrawloraLive（需要真实 API Key） ----------

API_KEY = os.getenv("CRAWLORA_API_KEY", "")


@unittest.skipUnless(API_KEY, "未设置 CRAWLORA_API_KEY，跳过真实请求测试")
class TestCrawloraLive(unittest.IsolatedAsyncioTestCase):
    async def test_fetch_major_final_day(self):
        """2026-12-13 Major 决赛日，tier=s，应返回 2 场比赛"""
        from api_client.crawlora import fetch_matches

        data = await fetch_matches("2026-12-13", tier="s")
        self.assertIsNotNone(data, "fetch_matches 返回 None，检查网络和 API Key")

        matches = parse_matches(data)
        self.assertGreaterEqual(len(matches), 2)

        names = {m.teams[0].name for m in matches} | {m.teams[1].name for m in matches}
        self.assertTrue(
            "FURIA" in names or "G2" in names,
            f"返回的比赛中没有预期的 Major 队伍，实际: {names}",
        )

        # status 应该是 finished（这场比赛已打完）
        statuses = {m.status for m in matches}
        self.assertIn("finished", statuses)

    async def test_fetch_returns_same_structure(self):
        """用解析器验证真实返回能被 parse_matches 处理"""
        from api_client.crawlora import fetch_matches

        data = await fetch_matches("2026-12-13", tier="s")
        if data is None:
            self.skipTest("请求失败，跳过结构验证")

        matches = parse_matches(data)
        for m in matches:
            self.assertTrue(m.id)
            self.assertTrue(m.start_time)
            self.assertEqual(len(m.teams), 2)
            self.assertTrue(m.tournament_name)


if __name__ == "__main__":
    unittest.main(verbosity=2)