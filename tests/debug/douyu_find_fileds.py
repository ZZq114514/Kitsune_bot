# tests/debug/douyu_find_fields.py

import httpx
import re

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://www.douyu.com/",
}

ROOMS = {
    "玩机器(回放中)": "6657",
    "冬瓜强": "63136",
}


async def main():
    import re, httpx

HEADERS = {"User-Agent": "Mozilla/5.0", "Referer": "https://www.douyu.com/"}

async def main():
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get("https://www.douyu.com/6657", headers=HEADERS)
        html = r.text

    print(f"HTML 长度 = {len(html)}")

    for needle in ("show_status", "videoLoop", "show_time"):
        idx = html.find(needle)
        print(f"\n{needle!r} 首次出现位置: {idx}")
        if idx == -1:
            continue

        # 打印前后各 2500 字符，看它所在的完整 JSON 对象
        start = max(0, idx - 2500)
        end = min(len(html), idx + 2500)
        snippet = html[start:end]
        print(f"--- 上下文 (位置 {start}~{end}) ---")
        print(snippet)
        print("--- 上下文结束 ---")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())