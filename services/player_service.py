from __future__ import annotations

from api_client.liquipedia import fetch_page
from cache.file_cache import get_cached_ignore_ttl_with_time, get_cached_with_time, set_cached
from parsers import parse_player_page
from models import Player
from resolvers.liquipedia_resolver import resolve_page_candidates
from .config import TTL_PLAYER
from .result import AmbiguousResult, ServiceResult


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
    hit = get_cached_with_time(cache_key, TTL_PLAYER)
    if hit:
        cached = Player.from_cache(hit[0])
        if cached is not None:
            return ServiceResult(data=cached, from_cache=True, fetched_at=hit[1])

    canonical, html = await fetch_page(page_name)
    if html is None:
        stale_hit = get_cached_ignore_ttl_with_time(cache_key)
        if stale_hit:
            stale = Player.from_cache(stale_hit[0])
            if stale is not None:
                return ServiceResult(
                    data=stale,
                    from_cache=True,
                    stale=True,
                    fetched_at=stale_hit[1],
                )
        return None

    # 重定向页（Danking → DANK1NG）用展开后的规范名当 id
    player = parse_player_page(html, canonical or page_name)
    if player is None:
        return None

    set_cached(cache_key, player.to_dict())
    # 同一页面换个写法（Danking / DANK1NG）时规范名也写一份，省一次 parse
    if canonical and canonical != page_name:
        set_cached(f"player:{canonical}", player.to_dict())
    return ServiceResult(data=player)
