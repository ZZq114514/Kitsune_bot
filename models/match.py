from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

@dataclass
class MatchTeam:
    name: str
    score: Optional[int] = None
    winner: bool = False

    def to_dict(self) -> dict[str,Any]:
        return {
            "name": self.name,
            "score": self.score,
            "winner": self.winner,
        }

    @classmethod
    def from_dict(cls, data: dict[str,Any]) -> MatchTeam:
        return cls(
            name=data.get("name", ""),
            score=data.get("score"),
            winner=data.get("winner", False),
        )

@dataclass
class Match:
    id: int
    status: str
    start_time: str
    best_of: int = 0
    tier: str = ""
    tournament_name: str = ""
    teams: list[MatchTeam] = field(default_factory=list)

    def to_dict(self) -> dict[str,Any]:
        return {
            "id": self.id,
            "status": self.status,
            "start_time": self.start_time,
            "best_of": self.best_of,
            "tier": self.tier,
            "tournament_name": self.tournament_name,
            "teams": [t.to_dict() for t in self.teams],
        }

    @classmethod
    def from_dict(cls, data: dict[str,Any]) -> Match:
        return cls(
            id=data.get("id", 0),
            status=data.get("status", ""),
            start_time=data.get("start_time", ""),
            best_of=data.get("best_of", 0),
            tier=data.get("tier", ""),
            tournament_name=data.get("tournament_name", ""),
            teams=[MatchTeam.from_dict(t) for t in data.get("teams") or []],
        )