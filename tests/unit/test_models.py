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

from models import Player, Ranking, Team, Person, RosterMember
from models.player import PLAYER_SCHEMA_VERSION


# ---------- TestPlayer ----------

class TestPlayer(unittest.TestCase):
    def _make_m0nesy(self) -> Player:
        return Player(
            id="m0NESY",
            name="Ilya Osipov",
            countries=["Russia"],
            birth_date="2005-05-01",
            status="Active",
            team="Falcons",
            roles=["狙击手"],
        )

    def test_construct(self):
        p = self._make_m0nesy()
        self.assertEqual(p.id, "m0NESY")
        self.assertEqual(p.countries, ["Russia"])
        self.assertEqual(p.birth_date, "2005-05-01")
        self.assertEqual(p.team, "Falcons")
        self.assertEqual(p.roles, ["狙击手"])

    def test_countries_keep_order(self):
        """双国籍：第一个是主国籍，顺序不能乱。"""
        p = Player(countries=["Russia", "Ukraine"])
        self.assertEqual(p.countries, ["Russia", "Ukraine"])
        self.assertEqual(p.country_or_district, "Russia")   # 旧字段读到的是主国籍

    def test_countries_default_empty(self):
        p = Player()
        self.assertEqual(p.countries, [])
        self.assertEqual(p.country_or_district, "")

    def test_countries_not_shared(self):
        p1, p2 = Player(), Player()
        p1.countries.append("Russia")
        self.assertEqual(p2.countries, [])

    def test_roundtrip_multiple_countries(self):
        p = Player(id="bodyaN", countries=["Russia", "Ukraine"])
        restored = Player.from_dict(p.to_dict())
        self.assertEqual(restored.countries, ["Russia", "Ukraine"])
        self.assertEqual(restored, p)

    def test_from_dict_legacy_single_country(self):
        """旧缓存的 country_or_district 单值写法仍可读。"""
        p = Player.from_dict({"id": "Donk", "country_or_district": "Russia"})
        self.assertEqual(p.countries, ["Russia"])

    def test_from_dict_countries_wins_over_legacy(self):
        p = Player.from_dict({
            "id": "bodyaN",
            "countries": ["Russia", "Ukraine"],
            "country_or_district": "Russia",
        })
        self.assertEqual(p.countries, ["Russia", "Ukraine"])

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

    def test_to_dict(self):
        d = self._make_m0nesy().to_dict()
        self.assertEqual(d["schema"], PLAYER_SCHEMA_VERSION)
        self.assertEqual(d["countries"], ["Russia"])
        self.assertEqual(d["romanized_name"], "")
        self.assertIsInstance(d["roles"], list)

    def test_roundtrip_with_romanized_name(self):
        p = Player(
            id="Donk",
            name="Данил Крышковец",
            romanized_name="Danil Kryshkovets",
            countries=["Russia"],
        )
        restored = Player.from_dict(p.to_dict())
        self.assertEqual(restored.romanized_name, "Danil Kryshkovets")
        self.assertEqual(restored.name, "Данил Крышковец")
        self.assertEqual(restored, p)

    def test_from_cache_accepts_fresh_payload(self):
        p = self._make_m0nesy()
        self.assertEqual(Player.from_cache(p.to_dict()), p)

    def test_from_cache_rejects_old_schema(self):
        """旧缓存（没有 schema）当作未命中，避免沿用旧解析口径。"""
        payload = self._make_m0nesy().to_dict()
        payload.pop("schema")
        self.assertIsNone(Player.from_cache(payload))

    def test_from_cache_ignores_garbage(self):
        self.assertIsNone(Player.from_cache("not a dict"))
        self.assertIsNone(Player.from_cache(None))

    def test_roundtrip(self):
        p = self._make_m0nesy()
        self.assertEqual(Player.from_dict(p.to_dict()), p)

    def test_from_dict_empty(self):
        p = Player.from_dict({})
        self.assertEqual(p.id, "")
        self.assertEqual(p.countries, [])
        self.assertEqual(p.roles, [])


# ---------- TestRanking（Ranking 模型保留，供 /排名 指令使用） ----------

class TestRanking(unittest.TestCase):
    def test_construct(self):
        r = Ranking(
            rank=2,
            team_name="Team Vitality",
            points=1565.0,
            global_rank=3,
            region="Europe",
        )
        self.assertEqual(r.rank, 2)
        self.assertEqual(r.team_name, "Team Vitality")
        self.assertEqual(r.points, 1565.0)
        self.assertEqual(r.global_rank, 3)
        self.assertEqual(r.region, "Europe")

    def test_points_none(self):
        self.assertIsNone(Ranking(rank=59).points)

    def test_to_dict(self):
        r = Ranking(rank=2, team_name="TYLOO", points=1565.0, region="Europe")
        self.assertEqual(
            r.to_dict(),
            {
                "rank": 2,
                "team_name": "TYLOO",
                "points": 1565.0,
                "global_rank": None,
                "region": "Europe",
            },
        )

    def test_roundtrip(self):
        r = Ranking(
            rank=2,
            team_name="TYLOO",
            points=1565.0,
            global_rank=3,
            region="Europe",
        )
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
        """Player → to_dict → from_dict 完整链路（含双国籍）"""
        p = Player(
            id="bodyaN",
            name="Bogdan Goncharov",
            countries=["Russia", "Ukraine"],
            birth_date="1998-01-21",
            status="Active",
            team="",
            roles=["rifle"],
        )
        restored = Player.from_dict(p.to_dict())
        self.assertEqual(restored, p)
        self.assertEqual(restored.countries, ["Russia", "Ukraine"])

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
