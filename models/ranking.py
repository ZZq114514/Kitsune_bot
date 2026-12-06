from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class Ranking:
    """单个排名记录。不关心来源，只存结果；来源由 Team 上的字段名体现。"""

    rank: int
    points: Optional[float] = None       # Valve 排名有积分，HLTV 通常没有
    region: str = ""                     # 赛区排名时填赛区名（如 Europe）；全球排名留空
    updated_at: str = ""                 # 排名更新时间，YYYY-MM-DD

    def to_dict(self) -> dict[str, Any]:
        return {
            "rank": self.rank,
            "points": self.points,
            "region": self.region,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Ranking":
        return cls(
            rank=data.get("rank", 0),
            points=data.get("points"),
            region=data.get("region", ""),
            updated_at=data.get("updated_at", ""),
        )