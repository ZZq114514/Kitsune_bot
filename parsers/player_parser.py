from __future__ import annotations
from typing import Optional

from bs4 import BeautifulSoup
from bs4.element import Tag

from models import Player
from ._utils import normalize_birth_date, split_roles

# 国籍行的标签名（Liquipedia 渲染出来是 Nationality，个别页面写 Country）
_COUNTRY_KEYS = ("nationality", "nationalities", "country")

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

def _extract_countries(infobox: Tag) -> list[str]:
    '''提取国籍列表，支持双国籍。

    Liquipedia 用 |country= 和 |country2= 两个字段，渲染成同一行里的两个国旗链接：

        <span class="flag"><a href="/counterstrike/Category:Russia">…</a></span>
        <a href="/counterstrike/Category:Russia">Russia</a><br/>
        <span class="flag"><a href="/counterstrike/Category:Ukraine">…</a></span>
        <a href="/counterstrike/Category:Ukraine">Ukraine</a>

    get_text() 会拼成 "Russia Ukraine"，没法再拆，所以直接收集指向
    /counterstrike/Category:<国家> 的链接文本，顺序即主国籍在前。
    '''
    for desc in infobox.select(".infobox-description"):
        key = desc.get_text(strip=True).rstrip(":").strip().lower()
        if key not in _COUNTRY_KEYS:
            continue

        value_tag = desc.find_next_sibling()
        if not value_tag:
            return []

        countries: list[str] = []
        for link in value_tag.select('a[href^="/counterstrike/Category:"]'):
            name = link.get_text(" ", strip=True)
            if name and name not in countries:
                countries.append(name)
        if countries:
            return countries

        # 兜底：没有国旗链接时按逗号切（不会按空格切，"United States" 不能被拆开）
        raw = value_tag.get_text(" ", strip=True).replace("\xa0", " ")
        return [part.strip() for part in raw.split(",") if part.strip()]
    return []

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

    soup = BeautifulSoup(html, "lxml")
    infobox = soup.select_one(".fo-nttax-infobox")
    if not infobox:
        return None

    pairs = _extract_infobox_pairs(infobox)

    # 面向中文社群：优先原名（李俊琪 / 苏景深 这类写法才是用户要看的），
    # 罗马音另外存一份，展示时补成 "李俊麒（Li Junqi）"
    romanized_name = pairs.get("Romanized Name", "")
    real_name = pairs.get("Name", "") or romanized_name

    return Player(
        id=page_name,
        name=real_name,
        romanized_name=romanized_name,
        countries=_extract_countries(infobox),
        birth_date=normalize_birth_date(pairs.get("Born", "")),
        status=pairs.get("Status", ""),
        team=pairs.get("Team", ""),
        roles=split_roles(pairs.get("Role", "") or pairs.get("Roles") or ""),
    )
