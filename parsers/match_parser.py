from __future__ import annotations

from typing import Any

from models import Match, MatchTeam


def parse_matches(data: dict[str,Any]) -> list[Match]:
    '''解析Crawlora /bo3/match-history 返回的data对象
    输入的是data,就是响应的matches数组
    返回Match列表，失败返回空列表'''

    if not isinstance(data, dict):
        return []

    matches_raw = data.get("matches") or []
    result: list[Match] = []

    for m in matches_raw:
        teams = [
            MatchTeam(
                name=t.get("name"),
                score=t.get("score"),
                winner=bool(t.get("winner", False)),
            )
            for t in (m.get("teams") or [])
            if t.get("name")
        ]
        if len(teams) < 2:
            continue

        tournament = m.get("tournament") or {}

        result.append(Match(
            id=m.get("id", 0),
            status=m.get("status", ""),
            start_time=m.get("start_time", ""),
            best_of=m.get("best_of", 0),
            tier=m.get("tier", ""),
            tournament_name=tournament.get("name", ""),
            teams=teams,
        ))
    return result

