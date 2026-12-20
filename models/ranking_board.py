from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .ranking import Ranking

@dataclass
class RankingBoard:
    """赛区榜单"""
    region: str
    entries: list[Ranking] = field(default_factory=list)
    updated_at: str = ""
    major_slots: int = 0 # Major晋级名额，0表示v社还没发布

    source: str = "Liquipedia" # 数据来源

    @property
    def qualified(self) -> list[Ranking]:
        """进入 Major 名额内的条目。major_slots 为 0 时返回空列表。"""
        if self.major_slots <= 0:
            return []
        return [e for e in self.entries if e.rank <= self.major_slots]

    def to_dict(self) -> dict[str,Any]:
        return {
            "region": self.region,
            "entries": [e.to_dict() for e in self.entries],
            "updated_at": self.updated_at,
            "major_slots": self.major_slots,
            "source": self.source,
        }

    @classmethod
    def from_dict(cls, data: dict[str,Any]) -> RankingBoard:
        return cls(
            region=data.get("region", ""),
            entries=[Ranking.from_dict(e) for e in data.get("entries") or []],
            updated_at=data.get("updated_at", ""),
            major_slots=data.get("major_slots", 0),
            source=data.get("source", "Liquipedia"),
        )