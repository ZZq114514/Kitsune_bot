from __future__ import annotations

from api_client.liquipedia import fetch_page_html
from cache.file_cache import get_cached, get_cached_ignore_ttl, set_cached
from parsers import parse_player_page
from models import Player
from resolvers.candidates import resolve_page_candidates
from .config import TTL_PLAYER
from .result import AmbiguousResult, ServiceResult


def _cached_player(payload: object) -> Player | None:
    """缓存载荷还原成 Player。

    多国籍上线前写入的缓存只有 country_or_district 单值、没有 countries，
    一律当作未命中重新拉一次，免得用户看到半年前的旧字段。
    """
    if not isinstance(payload, dict) or "countries" not in payload:
        return None
    return Player.from_dict(payload)


async def get_player(
    query: str,
    page_name: str | None = None,
) -> ServiceResult[Player] | AmbiguousResult | None:
    """查询选手。

    page_name 为 None 时先解析候选：
      * 没有候选 → None（没找到）
      * 只有一个 → 直接查这个页面
      * 多个     → 返回 AmbiguousResult，由上层让用户选编号

    传入 page_name 时跳过解析，直接查该页面——用户选完编号走的就是这条路。
    """
    if page_name is None:
        candidates = await resolve_page_candidates(query, entity_type="player")
        if not candidates:
            return None
        if len(candidates) > 1:
            return AmbiguousResult(
                query=query,
                entity_type="player",
                candidates=candidates,
            )
        page_name = candidates[0].title

    cache_key = f"player:{page_name}"
    cached = _cached_player(get_cached(cache_key, TTL_PLAYER))
    if cached is not None:
        return ServiceResult(data=cached, from_cache=True)

    html = await fetch_page_html(page_name)
    if html is None:
        stale = _cached_player(get_cached_ignore_ttl(cache_key))
        if stale is not None:
            return ServiceResult(data=stale, from_cache=True, stale=True)
        return None

    player = parse_player_page(html, page_name)
    if player is None:
        return None

    set_cached(cache_key, player.to_dict())
    return ServiceResult(data=player)
