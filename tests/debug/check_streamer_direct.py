# tests/debug/check_streamer_direct.py

import asyncio
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from api_client.stream_status import check_streamer
from maps.streamers import STREAMERS


async def main():
    for s in STREAMERS:
        if not s.room_id:
            print(f"{s.name:20} {s.platform:8} room_id=None -> 跳过")
            continue
        result = await check_streamer(s.platform, s.room_id)
        print(f"{s.name:20} {s.platform:8} {s.room_id:12} -> {result!r}")


if __name__ == "__main__":
    asyncio.run(main())