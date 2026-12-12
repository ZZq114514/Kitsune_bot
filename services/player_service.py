from __future__ import annotations

from typing import Optional

from api_client.liquipedia import fetch_page_html
from cache.file_cache import get_cached, get_cached_ignore_ttl, set_cached
from parsers import parse_player_page
from models import Player
from resolvers.liquipedia_resolver import resolve_page
from .config import TTL_PLAYER
from .result import ServiceResult


async def get_player(query: str) -> Optional[ServiceResult[Player]]:
    """查询选手。返回 ServiceResult[Player]，失败返回 None。"""
    page_name = await resolve_page(query, entity_type="player")
    if not page_name:
        return None

    cache_key = f"player:{page_name}"
    cached = get_cached(cache_key, TTL_PLAYER)
    if cached:
        return ServiceResult(data=Player.from_dict(cached), from_cache=True)

    html = await fetch_page_html(page_name)
    if html is None:
        stale = get_cached_ignore_ttl(cache_key)
        if stale:
            return ServiceResult(data=Player.from_dict(stale), from_cache=True, stale=True)
        return None

    player = parse_player_page(html, page_name)
    if player is None:
        return None

    set_cached(cache_key, player.to_dict())
    return ServiceResult(data=player)