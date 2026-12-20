import asyncio
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.living_service import get_living_status
from plugins.tools import format_livings


async def main():
    entries = await get_living_status()

    print(f"\n=== get_living_status 返回 {len(entries)} 条 ===")
    for e in entries:
        print(f"  {e.streamer.name:20} {e.streamer.platform:8} is_live={e.is_live}")

    live_count = sum(1 for e in entries if e.is_live)
    print(f"\nis_live=True 的数量: {live_count}")

    text = format_livings(entries)
    print("\n=== format_living 输出 ===")
    print(text)


if __name__ == "__main__":
    asyncio.run(main())