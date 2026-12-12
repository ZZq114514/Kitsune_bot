from __future__ import annotations

import re
from typing import Optional

from api_client.liquipedia import search_page
from cache.file_cache import get_cached, set_cached
from maps.aliases import TEAM_ALIASES, PLAYER_ALIASES

RESOLVE_TTL = 7 * 24 * 3600
_ALIASES = {"team": TEAM_ALIASES, "player": PLAYER_ALIASES}


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower().replace("_", " "))


def _looks_like_event(title: str) -> bool:
    if re.search(r"\b(19|20)\d{2}\b", title):
        return True
    return any(k in title.lower() for k in ("major", "season", "qualifier", "cup", "league"))


def _score_title(query: str, title: str, entity_type: str) -> int:
    """给单个搜索结果标题打分。

    从 _pick_best 里抽出来，消歧（resolvers/candidates.py）要复用同一套规则，
    保证"选中的那个"和原来 resolve_page 选出来的完全一致。
    """
    q = _normalize(query)
    t = _normalize(title)

    score = 0
    if t == q:
        score += 100
    elif t.startswith(q):
        score += 50
    elif q in t:
        score += 10

    score -= len(title) // 5

    if entity_type == "team":
        if title.startswith("Team "):
            score += 30
        if len(title) <= 3 and not title.startswith("Team "):
            score -= 20
    elif entity_type == "player":
        if title.startswith("Team "):
            score -= 30
        if len(title) <= 12 and not title.startswith("Team "):
            score += 15

    if _looks_like_event(title):
        score -= 30

    return score


def _pick_best(query: str, results: list[dict], entity_type: str) -> Optional[str]:
    if not results:
        return None

    q = _normalize(query)

    # team 查询：优先选 "Team {query}" 形式的页面
    # 用户输入 spirit → Team Spirit 命中，而不是选手页 Spirit
    if entity_type == "team":
        for r in results:
            title = r.get("title", "")
            if title and _normalize(title) == f"team {q}":
                return title

    scored = [
        (_score_title(query, r["title"], entity_type), r["title"])
        for r in results
        if r.get("title")
    ]
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[0][1] if scored and scored[0][0] > 0 else None


async def resolve_page(query: str, entity_type: str = "team") -> Optional[str]:
    """把用户输入解析为 Liquipedia 准确页面名。
    entity_type: 'team' 或 'player'，用于别名表和评分区分。
    """
    normalized = _normalize(query)
    if not normalized:
        return None

    alias = _ALIASES.get(entity_type, {}).get(normalized)
    if alias:
        return alias

    cache_key = f"resolve:{entity_type}:{normalized}"
    cached = get_cached(cache_key, RESOLVE_TTL)
    if cached:
        return cached

    results = await search_page(query)
    if results is None:
        return None

    title = _pick_best(query, results, entity_type)
    if title:
        set_cached(cache_key, title)
    return title