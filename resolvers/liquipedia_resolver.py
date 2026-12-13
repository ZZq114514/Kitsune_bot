# resolvers/liquipedia_resolver.py

"""用户输入 → Liquipedia 页面名。

两条路径：
  * resolve_page()            —— 只取一个页面名（/战队 用）
  * resolve_page_candidates() —— 保留全部同名候选（/选手 消歧用）
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from api_client.liquipedia import fetch_page, prefix_search, search_page
from cache.file_cache import get_cached, set_cached
from maps import COUNTRY_OR_DISTRICT_MAP, SERVING_STATE
from maps.aliases import PLAYER_ALIASES, TEAM_ALIASES
from models import Player
from parsers import parse_player_page

RESOLVE_TTL = 7 * 24 * 3600
PLAYER_CACHE_TTL = 24 * 3600   # 和 services.config.TTL_PLAYER 保持一致，写穿用

# 候选缓存格式变更时 +1，避免旧结果（比如塌成单个候选的）继续被读到
CANDIDATE_CACHE_VERSION = 2

# 与最高分相差多少分以内算"同一档"
SCORE_WINDOW = 20

# 候选列表最多几项：QQ 里刷屏会很烦
MAX_CANDIDATES = 5

_ALIASES = {"team": TEAM_ALIASES, "player": PLAYER_ALIASES}


@dataclass
class PageCandidate:
    """一个候选页面：title 是 Liquipedia 页面名，display 是给用户看的描述。"""
    title: str
    display: str


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower().replace("_", " "))


def _base_name(title: str) -> str:
    """页面名的主名字：去掉末尾消歧后缀，"Zero (Li Junqi)" → "zero"。"""
    return _normalize(re.sub(r"\s*\([^)]*\)\s*$", "", title))


def _looks_like_event(title: str) -> bool:
    if re.search(r"\b(19|20)\d{2}\b", title):
        return True
    return any(k in title.lower() for k in ("major", "season", "qualifier", "cup", "league"))


def _score_title(query: str, title: str, entity_type: str) -> int:
    """给单个搜索结果标题打分。resolve_page 和消歧共用同一套规则。"""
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


async def _build_display(title: str, entity_type: str) -> str:
    """拼候选描述，同时把拉到的 Player 写穿缓存。

    先查缓存：如果页面已经被请求过，直接用缓存拼描述，不发请求。
    缓存未命中才请求，请求成功后写穿，后续 get_player(page_name=...) 直接命中。
    """
    if entity_type != "player":
        return title

    cache_key = f"player:{title}"
    player = Player.from_cache(get_cached(cache_key, PLAYER_CACHE_TTL))

    if player is None:
        canonical, html = await fetch_page(title)
        if not html:
            return title
        # 重定向页用展开后的规范名当 id，和 player_service 保持一致
        player = parse_player_page(html, canonical or title)
        if not player:
            return title
        set_cached(cache_key, player.to_dict())

    parts: list[str] = []
    if player.team:
        parts.append(player.team)
    if player.countries:
        parts.append(
            " / ".join(
                COUNTRY_OR_DISTRICT_MAP.get(country, country)
                for country in player.countries
            )
        )
    if player.status:
        parts.append(SERVING_STATE.get(player.status.lower(), player.status))

    return f"{title}（{'，'.join(parts)}）" if parts else title


async def resolve_page_candidates(
    query: str,
    entity_type: str = "player",
) -> list[PageCandidate]:
    """返回候选列表。0 个 = 没找到，1 个 = 唯一，多个 = 需要用户消歧。"""
    normalized = _normalize(query)
    if not normalized:
        return []

    # 1. 别名直接命中，单候选
    alias = _ALIASES.get(entity_type, {}).get(normalized)
    if alias:
        display = await _build_display(alias, entity_type)
        return [PageCandidate(title=alias, display=display)]

    # 2. 候选缓存
    cache_key = f"candidates:v{CANDIDATE_CACHE_VERSION}:{entity_type}:{normalized}"
    cached = get_cached(cache_key, RESOLVE_TTL)
    if isinstance(cached, list) and cached:
        return [PageCandidate(title=c["title"], display=c["display"]) for c in cached]

    # 3. 全文搜索 + 标题前缀搜索
    #    全文搜索只按正文相关度排，查 "zero" 只会返回一个 Zero 页面；
    #    同名不同人（Zero / Zero (Li Junqi) / Zero (Su Jingshen)）只有前缀搜索能看见。
    merged: list[dict] = []
    seen: set[str] = set()

    for r in (await search_page(query)) or []:
        title = r.get("title") or ""
        if title and title not in seen:
            seen.add(title)
            merged.append(r)

    if entity_type == "player":
        for r in (await prefix_search(query)) or []:
            title = r.get("title") or ""
            # 子页面（Zero/Results）和其它命名空间不是独立实体
            if not title or "/" in title or r.get("ns", 0) != 0:
                continue
            if title not in seen:
                seen.add(title)
                merged.append(r)

    if not merged:
        return []

    # 4. 评分：分差在窗口内，或者主名字与查询相同（同名变体）都留下
    scored = [
        (_score_title(query, r["title"], entity_type), r["title"])
        for r in merged
        if r.get("title")
    ]
    scored.sort(key=lambda x: x[0], reverse=True)
    if not scored or scored[0][0] <= 0:
        return []

    top = scored[0][0]
    picked = [
        (score, title)
        for score, title in scored
        # 只按 ">= top - SCORE_WINDOW" 过滤会把重名选手挤成单选：
        # Zero 115 分，Zero (Li Junqi) 47 分，差 68 分直接被丢掉。
        # 所以主名字相同的一律保留，再按分数截前 MAX_CANDIDATES 个。
        if score >= top - SCORE_WINDOW or _base_name(title) == normalized
    ][:MAX_CANDIDATES]

    # 唯一候选不用生成描述：调用方会直接查详情，省一次 parse
    if len(picked) == 1:
        title = picked[0][1]
        return [PageCandidate(title=title, display=title)]

    # 5. 生成 display（写穿缓存）并写候选缓存
    candidates: list[PageCandidate] = []
    for _, title in picked:
        display = await _build_display(title, entity_type)
        candidates.append(PageCandidate(title=title, display=display))

    set_cached(cache_key, [{"title": c.title, "display": c.display} for c in candidates])
    return candidates


async def resolve_page(query: str, entity_type: str = "team") -> Optional[str]:
    """把用户输入解析为唯一页面名（/战队 走这里）。

    只有单个结果时不要用候选逻辑：team 需要 "Team {query}" 优先的规则
    （spirit → Team Spirit，而不是选手页 Spirit）。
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
