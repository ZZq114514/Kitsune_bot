# tests/debug/douyu_room_diff.py

import re
import httpx

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://www.douyu.com/",
}

ROOMS = {
    "玩机器(回放中)": "6657",
    "冬瓜强": "63136",
    "QUQU": "5232",
}


def extract_room_fields(html: str) -> dict[str, str]:
    """提取所有 $ROOM.xxx = value 的字段赋值，兼容 window.$ROOM 和 $ROOM。"""
    fields: dict[str, str] = {}

    # 分散赋值：window.$ROOM.show_status = 1  或  $ROOM.show_status = 1
    pattern = re.compile(r"(?:window\.)?\$ROOM\.(\w+)\s*=\s*([^;\n]+)")
    for m in pattern.finditer(html):
        key = m.group(1)
        val = m.group(2).strip().strip('"').strip("'")
        fields[key] = val

    return fields


async def main():
    async with httpx.AsyncClient(timeout=15) as client:
        for name, rid in ROOMS.items():
            r = await client.get(f"https://www.douyu.com/{rid}", headers=HEADERS)
            fields = extract_room_fields(r.text)

            print(f"\n{'='*60}")
            print(f"{name}  room_id={rid}")
            print(f"提取到 {len(fields)} 个 $ROOM 字段")
            print("=" * 60)

            if not fields:
                print("  ❌ 没有提取到任何字段，打印含 $ROOM 的片段：")
                for m in re.finditer(r"\$ROOM", r.text):
                    start = max(0, m.start() - 50)
                    end = min(len(r.text), m.end() + 100)
                    print(f"    {r.text[start:end]!r}")
                    break
                continue

            # 关键字段优先展示
            key_fields = ["show_status", "videoLoop", "isLoop", "room_name",
                          "show_time", "start_time", "video_type", "is_replay",
                          "room_type", "is_show"]
            for k in key_fields:
                if k in fields:
                    print(f"  {k:15} = {fields[k]!r}")

            # 把所有其他字段也列出来，方便对比
            others = sorted(set(fields) - set(key_fields))
            if others:
                print(f"  其他字段: {others}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())