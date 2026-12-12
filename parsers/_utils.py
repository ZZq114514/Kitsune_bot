# parsers/_utils.py

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Iterator, Optional

from bs4.element import Tag
from maps import ROLE_EN_TO_ZH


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
    if not raw:
        return ""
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
    """把 'In-game leader Entry' 拆成 ['in-game leader', 'entry']。
    用 ROLE_EN_TO_ZH 的 key 做最长匹配，避免 'in-game leader' 被空格切碎。
    """
    if not raw:
        return []

    text = raw.lower().strip()
    text = re.sub(r"[,/]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    keys = sorted(ROLE_EN_TO_ZH.keys(), key=len, reverse=True)

    result: list[str] = []
    while text:
        for key in keys:
            if text == key or text.startswith(key + " "):
                result.append(key)
                text = text[len(key):].strip()
                break
        else:
            parts = text.split(" ", 1)
            result.append(parts[0])
            text = parts[1] if len(parts) > 1 else ""

    return result


def iter_infobox_pairs(infobox: Tag) -> Iterator[tuple[str, Tag]]:
    """遍历 Infobox 的 (键, 值节点) 对。键去掉末尾冒号。
    返回的是原始 Tag，调用方自己决定 get_text 还是解析子节点。
    """
    for desc in infobox.select(".infobox-description"):
        key = desc.get_text(strip=True).rstrip(":").strip()
        if not key:
            continue
        value_tag = desc.find_next_sibling()
        if value_tag is None:
            continue
        yield key, value_tag