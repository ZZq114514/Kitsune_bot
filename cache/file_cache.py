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


def get_cached(key: str, ttl: int) -> Optional[Any]:
    """命中且未过期返回 value，否则 None。"""
    path = _cache_path(key)
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None

    fetched_at = payload.get("fetched_at", 0)
    if time.time() - fetched_at > ttl:
        return None
    return payload.get("value")


def get_cached_ignore_ttl(key: str) -> Optional[Any]:
    """降级用：忽略 TTL，有缓存就返回。"""
    path = _cache_path(key)
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    return payload.get("value")


def set_cached(key: str, value: Any) -> None:
    path = _cache_path(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"fetched_at": time.time(), "value": value}
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")