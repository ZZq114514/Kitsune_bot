# tests/debug/debug_search_titles.py

"""调试脚本：打印 Liquipedia 搜索接口对不同关键词返回的页面标题。

用法：
    python tests/debug/debug_search_titles.py
"""

import asyncio
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from api_client.liquipedia import search_page

async def main():
    for q in ["spirit", "Team spirit", "spirit team"]:
        results = await search_page(q, limit=10)
        print(f"\n查询 {q!r}:")
        if results is None:
            print("  ❌ 返回 None")
            continue
        for r in results:
            print(f"  - {r['title']!r}")

asyncio.run(main())
