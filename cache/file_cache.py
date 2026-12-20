from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Optional

CACHE_DIR = Path("data/cache")


def _cache_path(key: str) -> Path:
    """key 可能含中文/空格，用 hash 做文件名，避免非法字符。"""
    digest = hashlib.md5(key.encode("utf-8")).hexdigest()
    return CACHE_DIR / f"{digest}.json"


def _load(key: str) -> Optional[tuple[Any, float]]:
    """读出 (value, fetched_at)，不看 TTL；没有或坏了返回 None。"""
    path = _cache_path(key)
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    return payload.get("value"), payload.get("fetched_at", 0.0)


def get_cached(key: str, ttl: int) -> Optional[Any]:
    """命中且未过期返回 value，否则 None。"""
    hit = get_cached_with_time(key, ttl)
    return hit[0] if hit else None


def get_cached_with_time(key: str, ttl: int) -> Optional[tuple[Any, float]]:
    """命中且未过期返回 (value, fetched_at)，否则 None。

    带 fetched_at 是为了在回复里告诉用户「数据更新于 X 前」。
    """
    hit = _load(key)
    if hit is None:
        return None
    value, fetched_at = hit
    if time.time() - fetched_at > ttl:
        return None
    return value, fetched_at


def get_cached_ignore_ttl(key: str) -> Optional[Any]:
    """降级用：忽略 TTL，有缓存就返回。"""
    hit = _load(key)
    return hit[0] if hit else None


def get_cached_ignore_ttl_with_time(key: str) -> Optional[tuple[Any, float]]:
    """降级用：忽略 TTL，返回 (value, fetched_at)。"""
    return _load(key)


def set_cached(key: str, value: Any) -> None:
    path = _cache_path(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"fetched_at": time.time(), "value": value}
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
