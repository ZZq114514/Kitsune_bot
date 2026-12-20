import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from bs4 import BeautifulSoup

html = (PROJECT_ROOT / "tests" / "fixtures" / "liquipedia" / "Valve_Regional_Standings.html").read_text(encoding="utf-8")
soup = BeautifulSoup(html, "lxml")

tables = soup.select("table.table2__table")
print(f"table2__table 数量: {len(tables)}")

for i, t in enumerate(tables):
    print(f"\n=== 表格 [{i}] ===")
    container = t.find_parent("div", class_=lambda c: c and "table2" in c)
    print(f"  find_parent(callable) → class={container.get('class') if container else None}")
    if container:
        top = container.select_one(".ranking-table__top-row-multiline")
        print(f"  container.select_one(.ranking-table__top-row-multiline) → {top.get_text(' ', strip=True) if top else None}")

    # 显式遍历祖先，按 class 列表精确匹配 "table2"
    el = t.parent
    exact = None
    while el is not None:
        classes = el.get("class") or []
        if "table2" in classes:
            exact = el
            break
        el = el.parent
    print(f"  显式遍历 → class={exact.get('class') if exact else None}")
    if exact:
        top2 = exact.select_one(".ranking-table__top-row-multiline")
        print(f"  exact.select_one → {top2.get_text(' ', strip=True) if top2 else None}")