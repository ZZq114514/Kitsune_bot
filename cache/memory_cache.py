from __future__ import annotations

import time
from typing import Any, Optional

# {key: (fetched_at, value)}
_store: dict[str, tuple[float, Any]] = {}


def get_cached(key: str, ttl: int) -> Optional[Any]:
    """命中且未过期返回 value，否则 None。
    用 `is not None` 判断命中，空列表 [] 也算有效缓存值。
    """
    entry = _store.get(key)
    if entry is None:
        return None
    fetched_at, value = entry
    if time.time() - fetched_at > ttl:
        return None
    return value


def get_cached_ignore_ttl(key: str) -> Optional[Any]:
    """降级用：忽略 TTL，有缓存就返回。"""
    entry = _store.get(key)
    return entry[1] if entry else None


def set_cached(key: str, value: Any) -> None:
    _store[key] = (time.time(), value)


def clear() -> None:
    """测试用：清空全部内存缓存。"""
    _store.clear()


def cleanup_expired(max_age: int = 86400) -> int:
    """删除超过 max_age 秒的条目，返回删除数量。
    可选：bot 启动时或定时任务调用，避免长期运行 key 无限增长。
    """
    now = time.time()
    expired = [k for k, (t, _) in _store.items() if now - t > max_age]
    for k in expired:
        _store.pop(k, None)
    return len(expired)