# tests/unit/test_models.py

"""模型层单元测试：Player / Team / Ranking 等数据类的构造与序列化。

用法：
    python -m unittest tests.unit.test_models -v
    python -m unittest discover -s tests -t . -v
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

import unittest
from datetime import date

from models import Player, PlayerStats, Ranking, Team, Person, RosterMember


# ---------- TestPlayerStats ----------

class TestPlayerStats(unittest.TestCase):
    def test_construct(self):
        s = PlayerStats(
            rating=1.28, kd=1.34, kast=75.3, adr=80.3,
            headshot=39.6, impact=0.52, kpr=0.79, dpr=0.59,
            kill=18840, death=14080, maps_played=998, rounds_played=23737,
        )
        self.assertAlmostEqual(s.rating, 1.28)
        self.assertAlmostEqual(s.kd, 1.34)
        self.assertAlmostEqual(s.kast, 75.3)
        self.assertAlmostEqual(s.adr, 80.3)
        self.assertAlmostEqual(s.headshot, 39.6)
        self.assertAlmostEqual(s.impact, 0.52)
        self.assertAlmostEqual(s.kpr, 0.79)
        self.assertAlmostEqual(s.dpr, 0.59)
        self.assertEqual(s.kill, 18840)
        self.assertEqual(s.death, 14080)
        self.assertEqual(s.maps_played, 998)
        self.assertEqual(s.rounds_played, 23737)

    def test_defaults(self):
        s = PlayerStats()
        self.assertIsNone(s.rating)
        self.assertIsNone(s.kd)
        self.assertEqual(s.kill, 0)
        self.assertEqual(s.maps_played, 0)

    def test_roundtrip(self):
        s = PlayerStats(
            rating=1.28, kd=1.34, kast=75.3, adr=80.3,
            headshot=39.6, impact=0.52, kpr=0.79, dpr=0.59,
            kill=18840, death=14080, maps_played=998, rounds_played=23737,
        )
        self.assertEqual(PlayerStats.from_dict(s.to_dict()), s)

    def test_from_dict_missing(self):
        s = PlayerStats.from_dict({})
        self.assertIsNone(s.rating)
        self.assertEqual(s.kill, 0)

    def test_from_dict_int_fields(self):
        s = PlayerStats.from_dict({"kill": 100, "death": 50})
        self.assertEqual(s.kill, 100)
        self.assertEqual(s.death, 50)


# ---------- TestPlayer ----------

class TestPlayer(unittest.TestCase):
    def _make_m0nesy(self) -> Player:
        return Player(
            id="m0NESY",
            name="Ilya Osipov",
            country_or_district="Russia",
            birth_date="2005-05-01",
            status="Active",
            team="Falcons",
            roles=["狙击手"],
            stats=PlayerStats(
                rating=1.28, kd=1.34, kast=75.3, adr=80.3,
                headshot=39.6, impact=0.52, kpr=0.79, dpr=0.59,
                kill=18840, death=14080, maps_played=998, rounds_played=23737,
            ),
        )

    def test_construct(self):
        p = self._make_m0nesy()
        self.assertEqual(p.id, "m0NESY")
        self.assertEqual(p.country_or_district, "Russia")
        self.assertEqual(p.birth_date, "2005-05-01")
        self.assertEqual(p.team, "Falcons")
        self.assertEqual(p.roles, ["狙击手"])
        self.assertIsNotNone(p.stats)
        self.assertAlmostEqual(p.stats.rating, 1.28)

    def test_age(self):
        p = self._make_m0nesy()
        # 2005-05-01 出生，2026 年已过生日，年龄 = 21
        self.assertEqual(p.age, date.today().year - 2005)

    def test_age_invalid_birth_date(self):
        self.assertIsNone(Player(birth_date="May 1, 2005").age)
        self.assertIsNone(Player(birth_date="").age)

    def test_birth_date_obj(self):
        p = Player(birth_date="2005-05-01")
        self.assertEqual(p.birth_date_obj, date(2005, 5, 1))

    def test_roles_independent(self):
        p1 = Player(roles=["狙击手"])
        p2 = Player(roles=["步枪手"])
        p1.roles.append("指挥")
        self.assertEqual(p2.roles, ["步枪手"])

    def test_default_roles_not_shared(self):
        p1, p2 = Player(), Player()
        p1.roles.append("狙击手")
        self.assertEqual(p2.roles, [])

    def test_to_dict_without_stats(self):
        p = Player(id="Jee", team="TYLOO")
        d = p.to_dict()
        self.assertNotIn("stats", d)
        self.assertIsNone(Player.from_dict(d).stats)

    def test_to_dict_with_stats(self):
        p = self._make_m0nesy()
        d = p.to_dict()
        self.assertIn("stats", d)
        self.assertIsInstance(d["stats"], dict)
        self.assertAlmostEqual(d["stats"]["rating"], 1.28)

    def test_roundtrip_with_stats(self):
        p = self._make_m0nesy()
        restored = Player.from_dict(p.to_dict())
        self.assertEqual(restored, p)
        self.assertIsNotNone(restored.stats)
        self.assertAlmostEqual(restored.stats.rating, 1.28)

    def test_roundtrip_without_stats(self):
        p = Player(id="Jee", team="TYLOO", roles=["AWPer"])
        self.assertEqual(Player.from_dict(p.to_dict()), p)

    def test_from_dict_empty(self):
        p = Player.from_dict({})
        self.assertEqual(p.id, "")
        self.assertEqual(p.roles, [])
        self.assertIsNone(p.stats)


# ---------- TestRanking（Ranking 模型保留，供 /排名 指令使用） ----------

class TestRanking(unittest.TestCase):
    def test_construct(self):
        r = Ranking(rank=2, points=1565.0, region="Asia", updated_at="2026-12-02")
        self.assertEqual(r.rank, 2)
        self.assertEqual(r.points, 1565.0)
        self.assertEqual(r.region, "Asia")
        self.assertEqual(r.updated_at, "2026-12-02")

    def test_points_none(self):
        self.assertIsNone(Ranking(rank=59).points)

    def test_to_dict(self):
        r = Ranking(rank=2, points=1565.0, region="Asia")
        self.assertEqual(
            r.to_dict(),
            {"rank": 2, "points": 1565.0, "region": "Asia", "updated_at": ""},
        )

    def test_roundtrip(self):
        r = Ranking(rank=2, points=1565.0, region="Asia", updated_at="2026-12-02")
        self.assertEqual(Ranking.from_dict(r.to_dict()), r)

    def test_from_dict_missing_rank(self):
        # 缺 rank 时默认 0；展示层应跳过 rank=0
        self.assertEqual(Ranking.from_dict({}).rank, 0)


# ---------- TestPerson / TestRosterMember ----------

class TestPerson(unittest.TestCase):
    def test_construct(self):
        p = Person(name="zhokiNg", country_or_district="China")
        self.assertEqual(p.name, "zhokiNg")
        self.assertEqual(p.country_or_district, "China")

    def test_roundtrip(self):
        p = Person(name="zhokiNg", country_or_district="China")
        self.assertEqual(Person.from_dict(p.to_dict()), p)


class TestRosterMember(unittest.TestCase):
    def test_construct(self):
        m = RosterMember(id="Jee", name="Ji Dongkai", role="AWPer")
        self.assertEqual(m.id, "Jee")
        self.assertEqual(m.name, "Ji Dongkai")
        self.assertEqual(m.role, "AWPer")

    def test_roundtrip(self):
        m = RosterMember(id="Jee", name="Ji Dongkai", role="AWPer")
        self.assertEqual(RosterMember.from_dict(m.to_dict()), m)


# ---------- TestTeam（已删除 region_ranking / world_ranking） ----------

class TestTeam(unittest.TestCase):
    def _make_tyloo(self) -> Team:
        return Team(
            name="TYLOO",
            region="cn",
            igl=[Person(name="Mercury", country_or_district="China")],
            coaches=[Person(name="zhokiNg", country_or_district="China")],
            analysts=[Person(name="ELEC", country_or_district="China")],
            roster=[
                RosterMember(id="JamYoung", role="Rifler"),
                RosterMember(id="Mercury", role="Rifler"),
                RosterMember(id="Moseyuh", role="Rifler"),
                RosterMember(id="Zero", role="Rifler"),
                RosterMember(id="Jee", role="AWPer"),
            ],
            website="https://tyloo.com",
            created="2007-01-01",
        )

    def test_construct(self):
        t = self._make_tyloo()
        self.assertEqual(t.name, "TYLOO")
        self.assertEqual(t.region, "cn")
        self.assertEqual(len(t.roster), 5)
        self.assertEqual(t.website, "https://tyloo.com")

    def test_no_ranking_fields(self):
        """确认 Team 不再持有排名字段"""
        t = self._make_tyloo()
        self.assertFalse(hasattr(t, "region_ranking"))
        self.assertFalse(hasattr(t, "world_ranking"))

    def test_roster_ids(self):
        t = self._make_tyloo()
        self.assertEqual(
            t.roster_ids,
            ["JamYoung", "Mercury", "Moseyuh", "Zero", "Jee"],
        )

    def test_to_dict_nested(self):
        d = self._make_tyloo().to_dict()
        self.assertNotIn("region_ranking", d)
        self.assertNotIn("world_ranking", d)
        self.assertIsInstance(d["roster"], list)
        self.assertIsInstance(d["roster"][0], dict)
        self.assertIsInstance(d["coaches"][0], dict)
        self.assertIsInstance(d["igl"][0], dict)

    def test_roundtrip(self):
        t = self._make_tyloo()
        self.assertEqual(Team.from_dict(t.to_dict()), t)

    def test_roundtrip_nested_are_instances(self):
        restored = Team.from_dict(self._make_tyloo().to_dict())
        self.assertIsInstance(restored.roster[0], RosterMember)
        self.assertIsInstance(restored.coaches[0], Person)
        self.assertIsInstance(restored.igl[0], Person)
        self.assertIsInstance(restored.analysts[0], Person)

    def test_from_dict_empty(self):
        t = Team.from_dict({})
        self.assertEqual(t.name, "")
        self.assertEqual(t.region, "")
        self.assertEqual(t.roster, [])
        self.assertEqual(t.coaches, [])

    def test_default_lists_not_shared(self):
        t1, t2 = Team(name="A"), Team(name="B")
        t1.roster.append(RosterMember(id="X"))
        self.assertEqual(t2.roster, [])

    def test_partial_fields(self):
        """只有 name 和 region 时，其他字段应为空"""
        t = Team(name="Spirit", region="ru")
        self.assertEqual(t.name, "Spirit")
        self.assertEqual(t.region, "ru")
        self.assertEqual(t.roster, [])
        self.assertEqual(t.coaches, [])
        self.assertEqual(t.website, "")


# ---------- TestEndToEnd ----------

class TestEndToEnd(unittest.TestCase):
    def test_player_full_flow(self):
        """Player → to_dict → from_dict 完整链路"""
        p = Player(
            id="m0NESY",
            name="Ilya Osipov",
            country_or_district="Russia",
            birth_date="2005-05-01",
            team="Falcons",
            roles=["狙击手"],
            stats=PlayerStats(rating=1.28, kd=1.34, maps_played=998),
        )
        restored = Player.from_dict(p.to_dict())
        self.assertEqual(restored, p)
        self.assertAlmostEqual(restored.stats.rating, 1.28)

    def test_team_full_flow(self):
        """Team → to_dict → from_dict 完整链路（无排名）"""
        t = Team(
            name="TYLOO",
            region="cn",
            coaches=[Person(name="zhokiNg", country_or_district="China")],
            roster=[
                RosterMember(id="Jee", role="AWPer"),
                RosterMember(id="JamYoung", role="Rifler"),
            ],
        )
        restored = Team.from_dict(t.to_dict())
        self.assertEqual(restored, t)
        self.assertEqual(restored.roster_ids, ["Jee", "JamYoung"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
