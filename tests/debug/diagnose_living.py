import asyncio
import json
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from api_client._http import get_client
from maps.streamers import STREAMERS

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept-Encoding": "gzip",
}


async def check_bili(s):
    headers = {**_HEADERS, "Referer": "https://live.bilibili.com/"}
    async with get_client() as client:
        r = await client.get(
            "https://api.live.bilibili.com/room/v1/Room/get_info",
            params={"room_id": s.room_id},
            headers=headers,
        )
    d = r.json()
    data = d.get("data") or {}
    print(f"  B站 code={d.get('code')} live_status={data.get('live_status')} "
          f"uname={data.get('uname')!r} title={data.get('title')!r}")


async def check_douyu(s):
    headers = {**_HEADERS, "Referer": "https://www.douyu.com/"}
    async with get_client() as client:
        r = await client.get(f"https://www.douyu.com/{s.room_id}", headers=headers)
    html = r.text
    m_status = re.search(r'\\?"show_status\\?"\s*:\s*(\d+)', html)
    m_loop = re.search(r'\\?"videoLoop\\?"\s*:\s*(\d+)', html)
    print(f"  斗鱼 HTTP={r.status_code} show_status={m_status.group(1) if m_status else 'N/A'} "
          f"videoLoop={m_loop.group(1) if m_loop else 'N/A'}")


async def check_huya(s):
    headers = {**_HEADERS, "Referer": "https://www.huya.com/"}
    async with get_client() as client:
        r = await client.get(f"https://www.huya.com/{s.room_id}", headers=headers)
    html = r.text
    m = re.search(r'var\s+TT_ROOM_DATA\s*=\s*(\{[^\n]+\});', html)
    if m:
        try:
            room = json.loads(m.group(1))
            print(f"  虎牙 isOn={room.get('isOn')} isReplay={room.get('isReplay')} "
                  f"isOff={room.get('isOff')} gameFullName={room.get('gameFullName')!r}")
        except json.JSONDecodeError:
            print("  虎牙 TT_ROOM_DATA JSON 解析失败")
    else:
        print(f"  虎牙 HTTP={r.status_code} TT_ROOM_DATA 未匹配")


async def main():
    for s in STREAMERS:
        if not s.room_id:
            print(f"{s.name:20} {s.platform:8} room_id=None → 跳过")
            continue
        print(f"\n{s.name:20} {s.platform:8} room_id={s.room_id}")
        try:
            if s.platform == "bilibili":
                await check_bili(s)
            elif s.platform == "douyu":
                await check_douyu(s)
            elif s.platform == "huya":
                await check_huya(s)
        except Exception as e:
            print(f"  ❌ 异常: {type(e).__name__}: {e}")


if __name__ == "__main__":
    asyncio.run(main())