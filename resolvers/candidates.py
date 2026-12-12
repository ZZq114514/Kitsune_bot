# resolvers/candidates.py

"""候选页解析：把同一个名字下的所有页面都找出来，交给上层做交互式消歧。

和 ``liquipedia_resolver.resolve_page`` 的区别：
后者只返回一个页面名，遇到重名选手（TYLOO 的 Zero、李俊琪的 Zero、苏景深的 Zero）
会直接挑错；这里保留全部同名候选，让用户自己选。

找同名的办法是**标题前缀搜索**（``list=prefixsearch``）：

    Zero
    Zero (Li Junqi)
    Zero (Su Jingshen)

全文搜索（``list=search``）做不到这件事——它按正文相关度排序，查询 "zero"
返回的唯一页面就是 ``Zero``，另外两个同名页根本进不了结果，所以只能兜底用。
"""

from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from typing import Any

from api_client.liquipedia import fetch_page_html, prefix_search, search_page
from cache.file_cache import get_cached_ignore_ttl, set_cached
from maps import COUNTRY_OR_DISTRICT_MAP, REGION_MAP, SERVING_STATE
from models import Player, Team
from parsers import parse_player_page, parse_team_page
from resolvers.liquipedia_resolver import (
    _ALIASES,
    _normalize,
    _score_title,
)

# 候选列表最多几项：QQ 里刷屏会很烦
MAX_CANDIDATES = 5

# 兜底路径（全文搜索）里，与最高分相差多少分以内算"同一档"
SCORE_WINDOW = 20


@dataclass
class PageCandidate:
    """一个可选的 Liquipedia 页面。"""

    title: str     # Liquipedia 页面名，如 "Zero (Li Junqi)"
    display: str   # 给人看的描述，如 "Zero（TYLOO，中国，现役）"


async def resolve_page_candidates(
    query: str,
    entity_type: str = "player",
) -> list[PageCandidate]:
    """把用户输入解析成候选页面列表。

    返回值的含义：
      * 空列表 → 没找到
      * 1 个   → 唯一结果，可以直接查（不会额外发 parse 请求）
      * 多个   → 需要用户消歧

    只在候选多于 1 个时才补全 display，避免唯一候选白花一次请求。
    """
    normalized = _normalize(query)
    if not normalized:
        return []

    # 1. 别名表命中：等价于唯一结果，不必搜索
    alias = _ALIASES.get(entity_type, {}).get(normalized)
    if alias:
        return [PageCandidate(title=alias, display=alias)]

    # 2. 选手：先按标题前缀找"同名不同人"的页面。
    #    注意不读 resolve:* 缓存——那份缓存只记了旧逻辑选中的单个页面名，
    #    拿它当唯一候选会把消歧直接短路掉。
    if entity_type == "player":
        same_name = await _same_name_titles(normalized)
        if same_name:
            if len(same_name) == 1:
                return [PageCandidate(title=same_name[0], display=same_name[0])]
            return await _build_candidates(same_name, entity_type)

    # 3. 兜底：用户输入不是页面名前缀（打错字、中文别名等），
    #    退回原来的全文搜索 + 评分规则
    titles = await _search_titles(query, entity_type)
    if not titles:
        return []
    if len(titles) == 1:
        return [PageCandidate(title=titles[0], display=titles[0])]
    return await _build_candidates(titles, entity_type)


async def _same_name_titles(normalized_query: str) -> list[str]:
    """标题前缀搜索里"主名字"与查询完全相同的页面，排除子页面和别的实体。"""
    results = await prefix_search(normalized_query)
    if not results:
        return []

    titles: list[str] = []
    for item in results:
        title = item.get("title") or ""
        # 子页面（Zero/Results、Zero/History）不是独立实体
        if not title or "/" in title or item.get("ns", 0) != 0:
            continue
        if _base_name(title) != normalized_query:
            continue
        if title not in titles:
            titles.append(title)

    # 完全同名的排最前，其余按分数、长度、字典序稳定排序
    titles.sort(key=lambda t: (-_score_title(normalized_query, t, "player"), len(t), t))
    return titles[:MAX_CANDIDATES]


async def _search_titles(query: str, entity_type: str) -> list[str]:
    """全文搜索兜底：打分排序后取同一档的标题。"""
    results = await search_page(query)
    if not results:
        return []

    scored: dict[str, int] = {}
    for item in results:
        title = item.get("title") or ""
        if title and title not in scored:
            scored[title] = _score_title(query, title, entity_type)
    if not scored:
        return []

    ranked = sorted(scored.items(), key=lambda kv: kv[1], reverse=True)
    best_score = ranked[0][1]
    if best_score <= 0:      # 全是无关页面，和 _pick_best 的判定保持一致
        return []

    normalized = _normalize(query)
    picked = [
        title
        for title, score in ranked
        # 分差在窗口内的是"同一档"；同名变体（Zero / Zero (Li Junqi)）
        # 因为 _score_title 的完全匹配 +100、短标题 +15，分差可能远超窗口，
        # 但它们正是要消歧的对象，所以按"主名字"再兜一层。
        if best_score - score <= SCORE_WINDOW or _base_name(title) == normalized
    ]
    return picked[:MAX_CANDIDATES]


async def _build_candidates(titles: list[str], entity_type: str) -> list[PageCandidate]:
    """补全每个候选的描述；某个失败就退回页面名，不影响其它候选。"""
    raw = await asyncio.gather(
        *(_build_display(title, entity_type) for title in titles),
        return_exceptions=True,
    )
    candidates: list[PageCandidate] = []
    for title, item in zip(titles, raw):
        display = item if isinstance(item, str) and item else title
        candidates.append(PageCandidate(title=title, display=display))
    return candidates


def _base_name(title: str) -> str:
    """页面名的主名字：去掉末尾消歧后缀，"Zero (Li Junqi)" → "zero"。"""
    return _normalize(re.sub(r"\s*\([^)]*\)\s*$", "", title))


async def _build_display(title: str, entity_type: str) -> str:
    """生成候选描述，如 "Zero（TYLOO，中国，现役）"；失败只回页面名。"""
    # 已经有实体缓存就不必再请求
    cached = get_cached_ignore_ttl(f"{entity_type}:{title}")
    if cached:
        parsed = _from_dict(entity_type, cached)
        if parsed is not None:
            return _format_display(title, entity_type, parsed)

    html = await fetch_page_html(title)
    if not html:
        return title

    parsed = _parse(entity_type, html, title)
    if parsed is None:
        return title

    # 顺手写入实体缓存：用户选中这个候选后 get_player 直接命中，
    # 不会再发一次 parse（Liquipedia 的 parse 限 1 次/30 秒）
    set_cached(f"{entity_type}:{title}", parsed.to_dict())
    return _format_display(title, entity_type, parsed)


def _parse(entity_type: str, html: str, title: str) -> Player | Team | None:
    """按实体类型选解析器。"""
    if entity_type == "team":
        return parse_team_page(html, title)
    return parse_player_page(html, title)


def _from_dict(entity_type: str, data: dict[str, Any]) -> Player | Team | None:
    """缓存字典还原成模型，脏数据一律当作没有。"""
    try:
        if entity_type == "team":
            return Team.from_dict(data)
        return Player.from_dict(data)
    except (AttributeError, TypeError, ValueError):
        return None


def _format_display(title: str, entity_type: str, obj: Player | Team) -> str:
    """拼成 "标题（队伍，国籍，状态）"，空字段自动省略。"""
    if isinstance(obj, Team):
        parts = [REGION_MAP.get(obj.region, obj.region), obj.created]
    else:
        parts = [
            obj.team,
            " / ".join(
                COUNTRY_OR_DISTRICT_MAP.get(country, country)
                for country in obj.countries
            ),
            SERVING_STATE.get(obj.status.lower(), obj.status),
        ]

    shown = [part for part in parts if part]
    return f"{title}（{'，'.join(shown)}）" if shown else title
