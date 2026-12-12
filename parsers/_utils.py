from __future__ import annotations

from typing import Any, Optional, Iterator
import re
from datetime import datetime
from bs4.element import Tag


def to_float(raw: Any) -> Optional[float]:
    if raw is None or raw == "":
        return None
    try:
        return float(raw)
    except (ValueError, TypeError):
        return None


def to_int(raw: Any) -> int:
    if raw is None or raw == "":
        return 0
    try:
        return int(raw)
    except (ValueError, TypeError):
        return 0

def normalize_birth_date(raw: str) -> str:
    '''
    将Liquipedia 的 Born 统一为 YYYY-MM-DD
    January 25, 2007 (age 19) -> 2007-01-25
    无法识别返回空字符串
    '''
    if not raw:
        return ""

    # 去年龄后缀
    cleaned = re.sub(r"\(.*?\)", "", raw).strip()

    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", cleaned):
        return cleaned

    for fmt in ("%B %d, %Y", "%d %B %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(cleaned, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue

    return ""

def split_roles(raw: str) -> list[str]:
    '''
    将 Role 值拆成小写列表
    '''
    if not raw:
        return []
    return [r.strip().lower() for r in re.split(r"[,/]", raw) if r.strip()]

def iter_infobox_pairs(infobox: Tag) -> Iterator[tuple[str,Tag]]:
    """
    遍历 Infobox 的（键，值节点）对。键去掉末尾冒号。
    返回原始 Tag, 调用方法决定 get_text 还是解析子节点
    """

    for desc in infobox.select(".infobox-description"):
        key = desc.get_text(strip=True).rstrip(":").strip()
        if not key:
            continue
        value_tag = desc.find_next_sibling()
        if value_tag is None:
            continue
        yield key, value_tag

