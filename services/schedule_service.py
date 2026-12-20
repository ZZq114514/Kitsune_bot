from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from api_client.crawlora import fetch_matches
from cache.memory_cache import get_cached, get_cached_ignore_ttl, set_cached
from parsers.match_parser import parse_matches
from models import Match

TTL_SCHEDULE = 1800          # 30 分钟


@dataclass
class ScheduleResult:
    """赛程查询结果：数据 + 是否过期缓存。"""
    matches: list[Match] = field(default_factory=list)
    stale: bool = False


async def get_schedule(date_str: str, tier: str = "s") -> Optional[ScheduleResult]:
    """获取指定日期的赛程。返回 ScheduleResult，完全无数据时返回 None。

    三级逻辑：
      1. 缓存命中且未过期 → 返回，stale=False
      2. 请求成功 → 解析 → 写缓存 → 返回，stale=False
      3. 请求失败 → 读过期缓存 → 返回，stale=True；无过期缓存 → None
    """
    cache_key = f"schedule:{tier}:{date_str}"

    cached = get_cached(cache_key, TTL_SCHEDULE)
    if cached is not None:
        return ScheduleResult(matches=cached, stale=False)

    data = await fetch_matches(date_str, tier=tier)
    if data is None:
        stale = get_cached_ignore_ttl(cache_key)
        if stale is not None:
            return ScheduleResult(matches=stale, stale=True)
        return None

    matches = parse_matches(data)
    set_cached(cache_key, matches)
    return ScheduleResult(matches=matches, stale=False)