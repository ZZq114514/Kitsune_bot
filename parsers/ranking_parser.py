from __future__ import annotations

import re
from typing import Optional

from bs4 import BeautifulSoup
from bs4.element import Tag

from models import Ranking, RankingBoard
from maps.major_slots import MAJOR_SLOTS

_REGION_MAP = {
    "global": "global",
    "europe": "europe",
    "americas": "americas",
    "asia": "asia",
}

_TOP_ROW_RE = re.compile(r"Unofficial\s+(\w+)\s+VRS")
_UPDATED_RE = re.compile(r"Last updated:\s*(\d{4}-\d{2}-\d{2})")


def _normalize_region(name: str) -> str:
    return _REGION_MAP.get(name.strip().lower(), name.strip().lower())


def _to_float(raw: str) -> Optional[float]:
    if not raw:
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def _to_optional_int(raw: str) -> Optional[int]:
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _find_top_row(table: Tag) -> Optional[Tag]:
    """向上找含class 'table2'的div
    取其中 .ranking-table_top-row-multiline"""
    el = table.parent
    while el is not None:
        classes = el.get("class") or []
        if "table2" in classes:
            return el.select_one(".ranking-table__top-row-multiline")
        el = el.parent
    return None


def _parse_table(table: Tag) -> Optional[RankingBoard]:
    top_row = _find_top_row(table)
    if top_row is None:
        return None

    top_text = top_row.get_text(" ", strip=True)
    m = _TOP_ROW_RE.search(top_text)
    if not m:
        return None
    region = _normalize_region(m.group(1))

    updated_m = _UPDATED_RE.search(top_text)
    updated_at = updated_m.group(1) if updated_m else ""

    headers = [th.get_text(" ", strip=True) for th in table.select("th")]
    col = {name: i for i, name in enumerate(headers)}

    entries: list[Ranking] = []
    for row in table.select("tr"):
        cells = row.select("td")
        if len(cells) < 4:
            continue

        def cell(name: str) -> str:
            idx = col.get(name)
            if idx is None or idx >= len(cells):
                return ""
            return cells[idx].get_text(" ", strip=True)

        rank_text = cell("Rank")
        if not rank_text.isdigit():
            continue

        entries.append(Ranking(
            rank=int(rank_text),
            team_name=cell("Team"),
            points=_to_float(cell("Points")),
            global_rank=_to_optional_int(cell("Global Rank")),
            region=cell("Region"),
        ))

    if not entries:
        return None

    return RankingBoard(
        region=region,
        entries=entries,
        updated_at=updated_at,
        major_slots=MAJOR_SLOTS.get(region, 0),
        source="Liquipedia",
    )


def parse_rankings_page(html: str) -> list[RankingBoard]:
    """解析 Valve_Regional_Standings 页面，返回 Global + 三个赛区的榜单。"""
    if not html:
        return []

    soup = BeautifulSoup(html, "lxml")
    boards: list[RankingBoard] = []
    for table in soup.select("table.table2__table"):
        board = _parse_table(table)
        if board is not None:
            boards.append(board)
    return boards