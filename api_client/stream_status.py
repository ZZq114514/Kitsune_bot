from __future__ import annotations

import json
import re
from typing import Optional

import httpx

from ._http import get_client


_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept-Encoding": "gzip"
}

# Bilibili
_BILI_API = "https://api.live.bilibili.com/room/v1/Room/get_info"

async def bilibili_is_live(room_id: str) -> Optional[bool]:
    """B站：live_status == 1 直播中 0/2为未开播/轮播"""
    try:
        client = get_client()
        r = await client.get(_BILI_API, params={"room_id": room_id}, headers=_HEADERS)
        r.raise_for_status()
        data = r.json()
    except (httpx.HTTPError, ValueError):
        return None
    if data.get("code") != 0:
        return None
    return (data.get("data") or {}).get("live_status") == 1

# 斗鱼
_DOUYU_SHOW_STATUS = re.compile(r'\\?"show_status\\?"\s*:\s*(\d+)')
_DOUYU_VIDEO_LOOP = re.compile(r'\\?"videoLoop\\?"\s*:\s*(\d+)')
_DOUYU_HEADERS = {**_HEADERS, "Referer": "https://www.douyu.com/"}

async def douyu_is_live(room_id: str) -> Optional[bool]:
    """斗鱼：show_status==1 且 videoLoop==0 为真人直播。
    show_status==2 未开播；videoLoop==1 为轮播回放。"""
    url = f"https://www.douyu.com/{room_id}"
    try:
        client = get_client()
        r = await client.get(url, headers=_DOUYU_HEADERS)
        r.raise_for_status()
    except httpx.HTTPError:
        return None

    m_status = _DOUYU_SHOW_STATUS.search(r.text)
    if not m_status:
        return None
    if int(m_status.group(1)) != 1:
        return False

    m_loop = _DOUYU_VIDEO_LOOP.search(r.text)
    if not m_loop:
        return True
    return int(m_loop.group(1)) == 0

# 虎牙
_HUYA_TT_ROOM = re.compile(r'var\s+TT_ROOM_DATA\s*=\s*(\{[^\n]+\});')
_HUYA_HEADERS = {**_HEADERS, "Referer": "https://www.huya.com/"}


async def huya_is_live(room_id: str) -> Optional[bool]:
    """虎牙：TT_ROOM_DATA 里 isOn==true 且 isReplay==false 为真人直播。
    回放时 isOn=false、isReplay=true；未开播时 isOn=false、isOff=true。
    """
    url = f"https://www.huya.com/{room_id}"
    try:
        client = get_client()
        r = await client.get(url, headers=_HUYA_HEADERS)
        r.raise_for_status()
    except httpx.HTTPError:
        return None

    m = _HUYA_TT_ROOM.search(r.text)
    if not m:
        return None

    try:
        room = json.loads(m.group(1))
    except json.JSONDecodeError:
        return None

    return bool(room.get("isOn")) and not bool(room.get("isReplay"))

# 汇总
async def check_streamer(platform: str, room_id: str) -> Optional[bool]:
    if not room_id:
        return None
    if platform == "bilibili":
        return await bilibili_is_live(room_id)
    if platform == "douyu":
        return await douyu_is_live(room_id)
    if platform == "huya":
        return await huya_is_live(room_id)
    return None