from __future__ import annotations

import asyncio
from dataclasses import dataclass

from api_client.stream_status import check_streamer
from cache.memory_cache import get_cached, set_cached
from maps.streamers import STREAMERS,Streamer

TTL_LIVING = 180

@dataclass
class LiveEntry:
    streamer: Streamer
    is_live: bool

async def _check_one(s: Streamer) -> LiveEntry:
    live = await check_streamer(s.platform, s.room_id or "")
    return LiveEntry(streamer=s, is_live=bool(live))

async def get_living_status() -> list[LiveEntry]:
    """被动触发:仅在 /living 指令被@时被调用。
    
    无后台轮询。缓存3分钟是为了合并短时间内多次触发，避免同一窗口内重复打开三个平台的接口
    """
    cache_key = "living:status"
    cached = get_cached(cache_key, TTL_LIVING)
    if cached is not None:
        return cached

    results = await asyncio.gather(
        *(_check_one(s) for s in STREAMERS),
        return_exceptions=True,
    )

    entries: list[LiveEntry] = []
    for s, r in zip(STREAMERS, results):
        if isinstance(r,Exception):
            entries.append(LiveEntry(streamer=s, is_live=False))
        else:
            entries.append(r)
    set_cached(cache_key, entries)
    return entries
