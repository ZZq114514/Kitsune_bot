from __future__ import annotations
from typing import Optional

from bs4 import BeautifulSoup
from bs4.element import Tag

from models import Player
from ._utils import normalize_birth_date, split_roles

def _extract_infobox_pairs(infobox: Tag) -> dict[str,str]:
    '''从 Infobox中提取值{kay: value} 键去掉末尾冒号，空白归一化'''
    pairs: dict[str, str] = {}
    for desc in infobox.select(".infobox-description"):
        key = desc.get_text(strip=True).rstrip(":").strip()
        if not key:
            continue
        value_tag = desc.find_next_sibling()
        if not value_tag:
            continue

        value = value_tag.get_text(" ", strip=True)
        value = value.replace("\xa0", " ").strip()
        if value and value.lower() not in ("n/a", "tbd", "-"):
            pairs[key] = value
    return pairs

def parse_player_page(html: str, page_name: str) -> Optional[Player]:
    '''
    解析选手页为Player类
    Args:
        html: action=parse&prop=text 返回 HTML 片段
        page_name: 页面名 (Donk) 用于 Player.id
    
    Returns:
        Player 实例;Infobox 缺失时返回 None
    '''
    if not html or not page_name:
        return None

    soup = BeautifulSoup(html, "html.parser")
    infobox = soup.select_one(".fo-nttax-infobox")
    if not infobox:
        return None

    pairs = _extract_infobox_pairs(infobox)

    real_name = pairs.get("Romanized Name") or pairs.get("Name", "")

    return Player(
        id=page_name,
        name=real_name,
        country_or_district=pairs.get("Nationality", ""),
        birth_date=normalize_birth_date(pairs.get("Born", "")),
        status=pairs.get("Status", ""),
        team=pairs.get("Team", ""),
        roles=split_roles(pairs.get("Role", "") or pairs.get("Roles") or ""),
    )