from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

from resolvers.liquipedia_resolver import PageCandidate

T = TypeVar("T")


@dataclass
class ServiceResult(Generic[T]):
    """service 层返回包装：数据 + 是否来自缓存 + 是否为过期缓存。

    fetched_at 只在「读缓存」时有值，用来在回复里显示「数据更新于 X 前」。
    """
    data: T
    from_cache: bool = False
    stale: bool = False
    fetched_at: float | None = None


@dataclass
class AmbiguousResult:
    """查询命中了多个候选，需要用户先选一个才能继续。"""
    query: str
    entity_type: str
    candidates: list[PageCandidate]
