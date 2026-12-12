# parsers/liquipedia_team_parser.py

from __future__ import annotations

import re
from copy import copy
from typing import Optional

from bs4 import BeautifulSoup
from bs4.element import Tag

from models import Team, Person, RosterMember
from ._utils import iter_infobox_pairs

NON_PLAYER_ROLES = {"coach", "analyst", "manager", "assistant coach", "strategic coach"}

def _clean_text(tag: Tag) -> str:
    """取文本，归一化 nbsp 和多余空白。"""
    text = tag.get_text(" ", strip=True)
    return text.replace("\xa0", " ").strip()


def _parse_person_names(value_tag: Tag) -> list[Person]:
    """从 Infobox 的 value 节点提取人名列表。
    跳过国旗 span.flag，按 <br> 分隔多人。
    """
    tag = copy(value_tag)
    for flag in tag.find_all("span", class_="flag"):
        flag.decompose()
    for br in tag.find_all("br"):
        br.replace_with("\n__SPLIT__\n")
    text = tag.get_text(" ", strip=True).replace("\xa0", " ")
    names = [n.strip() for n in re.split(r"\s*__SPLIT__\s*", text) if n.strip()]
    return [Person(name=n) for n in names]


def _extract_created(raw: str) -> str:
    """从 ': 2015-12-06 : 2016-06-09' 提取第一个日期。"""
    m = re.search(r"\d{4}-\d{2}-\d{2}", raw)
    return m.group(0) if m else ""


def _extract_player_id(cell: Tag) -> str:
    """从 td[0] 提取选手 ID，跳过国旗链接。"""
    for a in cell.find_all("a"):
        href = a.get("href", "")
        if href.startswith("/counterstrike/Category:"):
            continue
        name = a.get_text(strip=True)
        if name:
            return name
    return ""


def _parse_roster(table: Tag) -> list[RosterMember]:
    """从阵容表格提取选手列表。
    Liquipedia 的 Player Roster 表格可能混入教练/分析师行，
    这些行第 3 列填 'Coach' 等非选手角色，应跳过——
    教练信息已由 Infobox 的 Coaches 字段提供。
    """
    members: list[RosterMember] = []
    for row in table.select("tr"):
        cells = row.select("td")
        if len(cells) < 2:
            continue

        role = _clean_text(cells[2]) if len(cells) > 2 else ""
        if role.lower() in NON_PLAYER_ROLES:
            continue

        player_id = _extract_player_id(cells[0])
        if not player_id:
            continue
        real_name = _clean_text(cells[1])
        members.append(RosterMember(id=player_id, name=real_name, role=role))
    return members


def _find_roster_table(soup: BeautifulSoup) -> Tag | None:
    """定位 Player Roster 章节下的阵容表格。"""
    for h in soup.find_all(["h2", "h3", "h4"]):
        text = h.get_text(strip=True).lower()
        if "roster" in text:
            table = h.find_next("table", class_="table2__table")
            if table:
                return table
            table = h.find_next("table")
            if table:
                return table
    return None


def parse_team_page(html: str, page_name: str) -> Optional[Team]:
    """解析 Liquipedia 战队页 HTML 为 Team。

    Args:
        html: action=parse&prop=text 返回的 HTML 片段
        page_name: 页面名（如 "Team_Spirit"），用作 Team.name 的 fallback
    """
    if not html or not page_name:
        return None

    soup = BeautifulSoup(html, "html.parser")
    infobox = soup.select_one(".fo-nttax-infobox")
    if not infobox:
        return None

    pairs: dict[str, Tag] = dict(iter_infobox_pairs(infobox))

    def text(key: str) -> str:
        tag = pairs.get(key)
        return _clean_text(tag) if tag else ""

    def persons(key: str) -> list[Person]:
        tag = pairs.get(key)
        return _parse_person_names(tag) if tag else []

    name = text("Team") or page_name.replace("_", " ")

    roster_table = _find_roster_table(soup)
    roster = _parse_roster(roster_table) if roster_table else []

    return Team(
        name=name,
        region=text("Region"),
        founders=persons("Founders"),
        ceo=persons("CEO"),
        manager=persons("Manager"),
        igl=persons("In-Game Leader"),
        coaches=persons("Coaches"),
        analysts=persons("Analysts"),
        roster=roster,
        website=text("Website"),
        created=_extract_created(text("Created")),
    )