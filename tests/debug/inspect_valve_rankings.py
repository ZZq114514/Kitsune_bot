"""
探查 Liquipedia Valve_Regional_Standings 页面结构。

用法：
    python tests/debug/inspect_valve_rankings.py

抓取页面 HTML，保存 fixture，打印：
  1. 所有表格的 class、表头、前 3 行数据
  2. 表格的祖先链（id / class）
  3. 表格附近的 tab 标签
  4. 表格自身及父级的 id
  5. "Last updated" 日期文本及其父元素
"""

from __future__ import annotations

import asyncio
import re
from pathlib import Path

import httpx
from bs4 import BeautifulSoup
from bs4.element import Tag

API = "https://liquipedia.net/counterstrike/api.php"
PAGE = "Valve_Regional_Standings"
HEADERS = {
    "User-Agent": "JiuHuBot/1.0 (QQ CS2 community bot; contact: your_email@example.com)",
    "Accept-Encoding": "gzip",
}

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
FIXTURE = PROJECT_ROOT / "tests" / "fixtures" / "liquipedia" / "Valve_Regional_Standings.html"


async def fetch() -> str | None:
    print(f"请求页面: {PAGE}")
    try:
        async with httpx.AsyncClient(headers=HEADERS, timeout=30) as client:
            r = await client.get(
                API,
                params={"action": "parse", "page": PAGE, "prop": "text", "format": "json"},
            )
            r.raise_for_status()
            data = r.json()
    except Exception as e:
        print(f"❌ 请求失败: {type(e).__name__}: {e}")
        return None

    if "error" in data:
        print(f"❌ API 错误: {data['error']}")
        return None
    return data["parse"]["text"]["*"]


def inspect_tables(soup: BeautifulSoup) -> None:
    tables = soup.find_all("table")
    print(f"\n--- 表格探查: 共 {len(tables)} 个 <table> ---")

    for idx, table in enumerate(tables):
        print(f"\n{'='*60}")
        print(f"表格 [{idx}]  class={table.get('class')}")

        heading = table.find_previous(["h2", "h3", "h4"])
        heading_text = heading.get_text(strip=True) if heading else "(无标题)"
        heading_tag = heading.name if heading else "None"
        print(f"  前置标题: <{heading_tag}> {heading_text!r}")

        headers = [th.get_text(" ", strip=True) for th in table.select("th")]
        print(f"  表头 ({len(headers)} 列): {headers}")

        rows = [r for r in table.select("tr") if r.select("td")]
        print(f"  数据行数: {len(rows)}")
        for i, row in enumerate(rows[:3]):
            cells = [c.get_text(" ", strip=True)[:40] for c in row.select("td")]
            print(f"    行{i+1}: {cells}")

        # --- 祖先链 ---
        print("  --- 祖先链 ---")
        for parent in table.parents:
            if parent.name in ("body", "html"):
                break
            cls = parent.get("class")
            pid = parent.get("id")
            if cls or pid:
                print(f"    <{parent.name} id={pid!r} class={cls}>")

        # --- 附近的 tab 标签 ---
        print("  --- 附近的 tab 标签 ---")
        tab_hits = table.find_all_previous(
            class_=re.compile(r"tab", re.IGNORECASE), limit=8
        )
        if not tab_hits:
            print("    (没有找到含 'tab' 的 class)")
        for tab in tab_hits:
            text = tab.get_text(" ", strip=True)[:80]
            print(f"    <{tab.name} class={tab.get('class')}> {text!r}")

        # --- 表格自身及父级 id（往上 6 层） ---
        print("  --- 表格自身及父级 id ---")
        el = table
        for _ in range(6):
            if el is None:
                break
            print(f"    <{el.name} id={el.get('id')!r} class={el.get('class')}>")
            el = el.parent


def inspect_dates(soup: BeautifulSoup) -> None:
    print(f"\n--- 'Last updated' 日期探查 ---")
    pattern = re.compile(r"Last updated[:\s]*(\d{4}-\d{2}-\d{2})", re.IGNORECASE)

    hits = 0
    for tag in soup.find_all(string=pattern):
        text = str(tag).strip()
        print(f"  匹配文本: {text!r}")
        parent = tag.parent
        if parent:
            print(f"    父元素: <{parent.name} class={parent.get('class')}>")
        hits += 1

    if hits == 0:
        print("  ⚠️ 没有匹配到 'Last updated: YYYY-MM-DD'，日期可能格式不同")
        for tag in soup.find_all(string=re.compile(r"updated", re.IGNORECASE)):
            print(f"  含 'updated' 的文本: {str(tag).strip()[:120]!r}")


async def main():
    html = await fetch()
    if not html:
        return

    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_text(html, encoding="utf-8")
    print(f"✅ HTML 已保存: {FIXTURE}  ({len(html)} 字符)")

    soup = BeautifulSoup(html, "lxml")
    inspect_tables(soup)
    inspect_dates(soup)


if __name__ == "__main__":
    asyncio.run(main())