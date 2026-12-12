'''
The role of this model is build the data-models to make a dict-data to a data-class
'''

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional, Any



@dataclass
class Player:
    id: str = ""
    name: str = ""
    country_or_district: str = ""
    birth_date: str = ""
    status: str = ""
    team: str = ""
    roles: list[str] = field(default_factory=list)

    # 数据派生
    @property
    def birth_date_obj(self) -> Optional[date]:
        if not self.birth_date:
            return None
        try:
            return datetime.strptime(self.birth_date, "%Y-%m-%d").date()
        except ValueError:
            return None

    @property
    def age(self) -> Optional[int]:
        bd = self.birth_date_obj
        if not bd:
            return None
        today = date.today()
        return today.year - bd.year - ((today.month, today.day) < (bd.month, bd.day))

    # 序列化
    def to_dict(self) -> dict[str, Any]:
        d = {
            "id": self.id,
            "name": self.name,
            "country_or_district": self.country_or_district,
            "birth_date": self.birth_date,
            "team": self.team,
            "status": self.status,
            "roles": list(self.roles),
        }
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Player":
        return cls(
            id=data.get("id", ""),
            name=data.get("name", ""),
            country_or_district=data.get("country_or_district", ""),
            birth_date=data.get("birth_date", ""),
            team=data.get("team", ""),
            status=data.get("status", ""),
            roles=list(data.get("roles") or []),
        )