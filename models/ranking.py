from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class Ranking:
    """单个排名记录。不关心来源，只存结果；来源由 Team 上的字段名体现。"""

    rank: int
    team_name: str = ""
    points: Optional[float] = None       # Valve 排名有积分，HLTV 通常没有
    global_rank: Optional[int] = None    # 区域榜单有；Global 榜单为None
    region: str = ""                     # 赛区排名时填赛区名（如 Europe）；全球排名留空


    def to_dict(self) -> dict[str, Any]:
        return {
            "rank": self.rank,
            "team_name": self.team_name,
            "points": self.points,
            "global_rank": self.global_rank,
            "region": self.region,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Ranking":
        return cls(
            rank=data.get("rank", 0),
            team_name=data.get("team_name", ""),
            points=data.get("points"),
            global_rank=data.get("global_rank"),
            region=data.get("region", ""),
        )