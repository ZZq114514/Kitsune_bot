'''
The role of this model is build the data-models to make a dict-data to a data-class
'''

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Optional

# 缓存 schema 版本：解析口径变化（多国籍、真名改回原名优先、记录罗马音）时 +1，
# 旧缓存自动失效，免得用户看到上一版逻辑存下来的数据。
PLAYER_SCHEMA_VERSION = 3


def _read_countries(data: dict[str, Any]) -> list[str]:
    """读取国籍列表，兼容旧缓存的 country_or_district 单值写法。"""
    raw = data.get("countries")
    if raw is None:
        raw = data.get("country_or_district", "")
    if isinstance(raw, str):
        raw = [raw]
    return [str(item).strip() for item in raw or [] if str(item).strip()]


@dataclass
class Player:
    id: str = ""
    name: str = ""
    romanized_name: str = ""   # 罗马音写法，和 name 不同时用来补括号
    countries: list[str] = field(default_factory=list)   # 多国籍，第一个是主国籍
    birth_date: str = ""
    status: str = ""
    team: str = ""
    roles: list[str] = field(default_factory=list)

    @property
    def country_or_district(self) -> str:
        """主国籍（第一个），保留旧字段的读法。"""
        return self.countries[0] if self.countries else ""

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
        return {
            "schema": PLAYER_SCHEMA_VERSION,
            "id": self.id,
            "name": self.name,
            "romanized_name": self.romanized_name,
            "countries": list(self.countries),
            "birth_date": self.birth_date,
            "team": self.team,
            "status": self.status,
            "roles": list(self.roles),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Player":
        return cls(
            id=data.get("id", ""),
            name=data.get("name", ""),
            romanized_name=data.get("romanized_name", ""),
            countries=_read_countries(data),
            birth_date=data.get("birth_date", ""),
            team=data.get("team", ""),
            status=data.get("status", ""),
            roles=list(data.get("roles") or []),
        )

    @classmethod
    def from_cache(cls, payload: object) -> "Player | None":
        """缓存载荷还原成 Player；版本不符或脏数据一律当作未命中。

        旧缓存（没有 schema、或 schema 版本更低）可能是上一版解析口径存下来的，
        比如真名还是罗马字、国籍还是单值，读到就会「改了不生效」。
        """
        if not isinstance(payload, dict):
            return None
        if payload.get("schema") != PLAYER_SCHEMA_VERSION:
            return None
        return cls.from_dict(payload)
