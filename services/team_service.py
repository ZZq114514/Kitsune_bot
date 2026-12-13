from __future__ import annotations

from typing import Optional

from api_client.liquipedia import fetch_page_html
from cache.file_cache import get_cached_ignore_ttl_with_time, get_cached_with_time, set_cached
from parsers import parse_team_page
from models import Team
from resolvers.liquipedia_resolver import resolve_page
from .config import TTL_TEAM
from .result import ServiceResult


async def get_team(query: str) -> Optional[ServiceResult[Team]]:
    """查询战队。返回 ServiceResult[Team]，失败返回 None。"""
    page_name = await resolve_page(query, entity_type="team")
    if not page_name:
        return None

    cache_key = f"team:{page_name}"
    hit = get_cached_with_time(cache_key, TTL_TEAM)
    if hit:
        return ServiceResult(
            data=Team.from_dict(hit[0]),
            from_cache=True,
            fetched_at=hit[1],
        )

    html = await fetch_page_html(page_name)
    if html is None:
        stale = get_cached_ignore_ttl_with_time(cache_key)
        if stale:
            return ServiceResult(
                data=Team.from_dict(stale[0]),
                from_cache=True,
                stale=True,
                fetched_at=stale[1],
            )
        return None

    team = parse_team_page(html, page_name)
    if team is None:
        return None

    set_cached(cache_key, team.to_dict())
    return ServiceResult(data=team)
