from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Any
from .ranking import Ranking


@dataclass
class Person:
    """战队相关人员"""
    name: str
    country_or_district: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "country_or_district": self.country_or_district,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Person":
        return cls(
            name=data.get("name", ""),
            country_or_district=data.get("country_or_district", ""),
        )


@dataclass
class RosterMember:
    """阵容中的选手"""
    id: str
    name: str = ""
    role: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "role": self.role,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RosterMember":
        return cls(
            id=data.get("id", ""),
            name=data.get("name", ""),
            role=data.get("role", ""),
        )


@dataclass
class Team:
    name: str
    region: str = ""                          # eu / na / cis
    founders: list[Person] = field(default_factory=list)
    ceo: list[Person] = field(default_factory=list)
    manager: list[Person] = field(default_factory=list)
    igl: list[Person] = field(default_factory=list)
    coaches: list[Person] = field(default_factory=list)
    analysts: list[Person] = field(default_factory=list)
    roster: list[RosterMember] = field(default_factory=list)

    # Valve 排名：region_ranking 决定 Major 资格，最重要
    region_ranking: Optional[Ranking] = None   # Valve 赛区排名
    world_ranking: Optional[Ranking] = None    # Valve 全球排名

    website: str = ""
    created: str = ""                          # 原始文本，暂不清洗

    # ---------- 便捷属性 ----------
    @property
    def roster_ids(self) -> list[str]:
        return [m.id for m in self.roster]

    # ---------- 序列化 ----------
    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "region": self.region,
            "founders": [p.to_dict() for p in self.founders],
            "ceo": [p.to_dict() for p in self.ceo],
            "manager": [p.to_dict() for p in self.manager],
            "igl": [p.to_dict() for p in self.igl],
            "coaches": [p.to_dict() for p in self.coaches],
            "analysts": [p.to_dict() for p in self.analysts],
            "roster": [r.to_dict() for r in self.roster],
            "region_ranking": self.region_ranking.to_dict() if self.region_ranking else None,
            "world_ranking": self.world_ranking.to_dict() if self.world_ranking else None,
            "website": self.website,
            "created": self.created,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Team":
        def _persons(key: str) -> list[Person]:
            return [Person.from_dict(p) for p in data.get(key) or []]

        def _ranking(key: str) -> Optional[Ranking]:
            raw = data.get(key)
            return Ranking.from_dict(raw) if raw else None

        return cls(
            name=data.get("name", ""),
            region=data.get("region", ""),
            founders=_persons("founders"),
            ceo=_persons("ceo"),
            manager=_persons("manager"),
            igl=_persons("igl"),
            coaches=_persons("coaches"),
            analysts=_persons("analysts"),
            roster=[RosterMember.from_dict(r) for r in data.get("roster") or []],
            region_ranking=_ranking("region_ranking"),
            world_ranking=_ranking("world_ranking"),
            website=data.get("website", ""),
            created=data.get("created", ""),
        )