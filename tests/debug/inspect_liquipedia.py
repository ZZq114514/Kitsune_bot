# tests/debug/inspect_liquipedia.py

"""
Liquipedia 页面结构探查脚本。

用法（从项目根目录运行）：
    python tests/debug/inspect_liquipedia.py Donk
    python tests/debug/inspect_liquipedia.py Team_Spirit
    python tests/debug/inspect_liquipedia.py Donk Team_Spirit ZywOo TYLOO

每次请求间隔 31 秒，遵守 Liquipedia 的 parse 速率限制（1次/30秒）。
HTML 自动保存到 tests/fixtures/liquipedia/{page}.html，供 parser 离线测试使用。
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import httpx
from bs4 import BeautifulSoup
from bs4.element import Tag

BASE = "https://liquipedia.net/counterstrike/api.php"
USER_AGENT = "JiuHuBot/1.0 (QQ CS2 community bot; contact: your_email@example.com)"
HEADERS = {"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"}

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_DIR = PROJECT_ROOT / "tests" / "fixtures" / "liquipedia"

# Infobox 中可能包含“多个人名”的字段，需要看原始 HTML 才能确定分隔符
MULTI_PERSON_KEYS = ("coach", "analyst", "manager", "ceo", "founder", "in-game leader")


def fetch_page_html(page: str) -> str | None:
    """请求 action=parse&prop=text，返回 HTML 字符串。"""
    print(f"\n{'='*70}")
    print(f"请求页面: {page}")
    print("=" * 70)
    try:
        r = httpx.get(
            BASE,
            headers=HEADERS,
            params={
                "action": "parse",
                "page": page,
                "prop": "text",
                "format": "json",
            },
            timeout=30,
        )
        r.raise_for_status()
        data = r.json()
        if "error" in data:
            print(f"❌ API 返回错误: {data['error'].get('info')}")
            return None
        print(f"✅ parse.title = {data['parse'].get('title')!r}")
        return data["parse"]["text"]["*"]
    except httpx.HTTPStatusError as e:
        print(f"❌ HTTP 错误: {e.response.status_code}")
        return None
    except Exception as e:
        print(f"❌ 请求失败: {type(e).__name__}: {e}")
        return None


def save_fixture(page: str, html: str) -> Path:
    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    path = FIXTURE_DIR / f"{page}.html"
    path.write_text(html, encoding="utf-8")
    print(f"✅ HTML 已保存: {path}  ({len(html)} 字符)")
    return path


def inspect_infobox(soup: BeautifulSoup) -> None:
    """打印 Infobox 容器 class 和所有键值对，并对多人字段打印原始 HTML。"""
    print("\n--- Infobox 探查 ---")

    candidates = ["fo-nttax-infobox", "infobox", "fo-nttax-infobox-wrapper"]
    infobox = None
    for cls in candidates:
        infobox = soup.select_one(f".{cls}")
        if infobox:
            print(f"✅ Infobox 容器 class = .{cls}")
            break

    if not infobox:
        print("❌ 未找到 Infobox 容器，打印所有含 'infobox' 的 class：")
        for tag in soup.find_all(class_=lambda c: c and "infobox" in c):
            print(f"  {tag.name}  class={tag.get('class')}")
        return

    pairs = infobox.select(".infobox-description")
    print(f"键值对数量: {len(pairs)}")
    for desc in pairs:
        key = desc.get_text(strip=True)
        value_div = desc.find_next_sibling()
        value = value_div.get_text(" ", strip=True) if value_div else ""
        if len(value) > 120:
            value = value[:120] + "..."
        print(f"  {key!r:30} -> {value!r}")

    if not pairs:
        print("\n⚠️ 未找到 .infobox-description，打印 Infobox 前 2000 字符：")
        print(infobox.prettify()[:2000])
        return

    # 对多人字段打印原始 HTML，确定分隔符是 <br>、<span> 还是空格
    print("\n--- 多人字段原始 HTML（用于确定分隔符） ---")
    for desc in pairs:
        key = desc.get_text(strip=True).lower()
        if any(k in key for k in MULTI_PERSON_KEYS):
            value_tag = desc.find_next_sibling()
            if value_tag:
                print(f"\n键: {desc.get_text(strip=True)!r}")
                print(value_tag.prettify()[:1500])


def inspect_roster(soup: BeautifulSoup) -> None:
    """打印阵容章节标题、表格结构、以及每一列的原始 HTML（帮助识别角色列）。"""
    print("\n--- 阵容表格探查 ---")

    found = False
    for h in soup.find_all(["h2", "h3", "h4"]):
        text = h.get_text(strip=True)
        if any(kw in text.lower() for kw in ("roster", "player", "active")):
            found = True
            print(f"\n标题: {text!r}  tag={h.name}  id={h.get('id')}")
            table = h.find_next("table")
            if not table:
                print("  ⚠️ 该标题下没有表格")
                continue
            print(f"  表格 class = {table.get('class')}")

            # 表头
            headers = table.select("th")
            header_texts = [th.get_text(" ", strip=True) for th in headers]
            print(f"  表头 ({len(headers)} 列): {header_texts}")

            # 表头原始 HTML（可能表头里就有角色图标）
            print("\n  --- 表头原始 HTML ---")
            for i, th in enumerate(headers):
                print(f"    th[{i}]: {th.prettify()[:600]}")

            # 数据行
            rows = table.select("tr")
            data_rows = [r for r in rows if r.select("td")]
            print(f"\n  数据行数: {len(data_rows)}")

            if data_rows:
                first_row = data_rows[0]
                cells = first_row.select("td")
                print(f"\n  --- 第一行 {len(cells)} 个单元格的原始 HTML ---")
                for i, cell in enumerate(cells):
                    print(f"\n    td[{i}]:")
                    print(cell.prettify()[:1500])

            # 只探查第一个匹配的表格
            return

    if not found:
        print("❌ 未找到 roster/player 相关标题")
        print("\n所有 h2 标题：")
        for h in soup.find_all("h2"):
            print(f"  {h.get_text(strip=True)!r}")


def inspect_page(page: str) -> None:
    html = fetch_page_html(page)
    if not html:
        return

    save_fixture(page, html)
    soup = BeautifulSoup(html, "html.parser")
    inspect_infobox(soup)
    inspect_roster(soup)


def main():
    pages = sys.argv[1:]
    if not pages:
        print("用法: python tests/debug/inspect_liquipedia.py <页面名> [<页面名> ...]")
        print("示例: python tests/debug/inspect_liquipedia.py Donk Team_Spirit")
        sys.exit(1)

    for i, page in enumerate(pages):
        inspect_page(page)
        if i < len(pages) - 1:
            print(f"\n⏳ 等待 31 秒（Liquipedia parse 速率限制）...")
            time.sleep(31)


if __name__ == "__main__":
    main()
