# tests/integration/test_integration.py

"""
联调测试：请求层 → 解析层 → 数据模型层

用法（建议从项目根目录运行）：
    python tests/integration/test_integration.py          # fixture 模式（离线，快）
    python tests/integration/test_integration.py --live   # 真实请求 Liquipedia（慢，遵守 1次/30秒）

fixture 模式：跳过请求层，只测解析层 + 模型层。
--live 模式：真实请求 → 解析 → 模型，三层全链路，请求成功后自动更新 fixture。
"""

import asyncio
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from api_client.liquipedia import fetch_page_html
from parsers import parse_player_page, parse_team_page
from models import Player, Team

FIXTURE_DIR = PROJECT_ROOT / "tests" / "fixtures" / "liquipedia"
LIVE = "--live" in sys.argv


async def get_html(page: str) -> str | None:
    """fixture 优先；--live 时真实请求并更新 fixture。"""
    fixture = FIXTURE_DIR / f"{page}.html"

    if fixture.exists() and not LIVE:
        print(f"  [fixture] 读取 {fixture.name}")
        return fixture.read_text(encoding="utf-8")

    print(f"  [live] 请求 Liquipedia: {page}")
    html = await fetch_page_html(page)
    if html:
        FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
        fixture.write_text(html, encoding="utf-8")
        print(f"  [live] 已更新 fixture: {fixture.name}  ({len(html)} 字符)")
    return html


async def check_player(page: str, expected: dict) -> None:
    print(f"\n=== 选手链路: {page} ===")

    html = await get_html(page)
    assert html, "请求层返回 None"
    print(f"  [1/3] 请求层 ✓  ({len(html)} 字符)")

    player = parse_player_page(html, page)
    assert player is not None, "解析层返回 None"
    print(f"  [2/3] 解析层 ✓  Player(id={player.id!r})")

    for field, want in expected.items():
        got = getattr(player, field)
        assert got == want, f"{field} 期望 {want!r}，实际 {got!r}"

    restored = Player.from_dict(player.to_dict())
    assert restored == player, "序列化往返不一致"
    print(f"  [3/3] 模型层 ✓  字段断言 + 序列化往返通过")

    print(f"  最终: id={player.id!r}  team={player.team!r}  "
          f"roles={player.roles}  age={player.age}")


async def check_team(
    page: str,
    expected: dict,
    coaches: list[str],
    roster_ids: list[str],
) -> None:
    print(f"\n=== 战队链路: {page} ===")

    html = await get_html(page)
    assert html, "请求层返回 None"
    print(f"  [1/3] 请求层 ✓  ({len(html)} 字符)")

    team = parse_team_page(html, page)
    assert team is not None, "解析层返回 None"
    print(f"  [2/3] 解析层 ✓  Team(name={team.name!r})")

    for field, want in expected.items():
        got = getattr(team, field)
        assert got == want, f"{field} 期望 {want!r}，实际 {got!r}"

    coach_names = {p.name for p in team.coaches}
    for name in coaches:
        assert name in coach_names, f"coaches 缺少 {name!r}，实际: {coach_names}"

    for pid in roster_ids:
        assert pid in team.roster_ids, f"roster 缺少 {pid!r}，实际: {team.roster_ids}"

    restored = Team.from_dict(team.to_dict())
    assert restored == team, "序列化往返不一致"
    print(f"  [3/3] 模型层 ✓  字段断言 + 序列化往返通过")

    print(f"  最终: name={team.name!r}  region={team.region!r}  "
          f"created={team.created!r}")
    print(f"  roster: {team.roster_ids}")
    print(f"  coaches: {[p.name for p in team.coaches]}")
    print(f"  igl: {[p.name for p in team.igl]}")


async def main():
    passed, failed = 0, 0

    async def run(name: str, coro) -> None:
        nonlocal passed, failed
        try:
            await coro
            passed += 1
        except AssertionError as e:
            print(f"  ✗ {name} 失败: {e}")
            failed += 1
        except Exception as e:
            print(f"  ✗ {name} 异常: {type(e).__name__}: {e}")
            failed += 1

    print("=" * 60)
    print(f"联调测试（{'live' if LIVE else 'fixture'} 模式）")
    print("=" * 60)

    # ---------- 选手链路 ----------
    await run("选手链路", check_player("Donk", {
        "id": "Donk",
        "name": "Данил Крышковец",   # 原名优先（罗马音只作兜底）
        "country_or_district": "Russia",
        "birth_date": "2007-01-25",
        "status": "Active",
        "team": "Team Spirit",
        "roles": ["entry"],
    }))

    # ---------- live 模式限速 ----------
    if LIVE:
        print("\n⏳ 等待 31 秒（Liquipedia parse 限 1次/30秒）...")
        await asyncio.sleep(31)

    # ---------- 战队链路 ----------
    await run("战队链路", check_team(
        "Team_Spirit",
        expected={
            "name": "Team Spirit",
            "region": "CIS",
            "created": "2015-12-06",
        },
        coaches=["hally", "S0tF1k"],
        roster_ids=["donk", "magixx", "zont1x"],
    ))

    # ---------- 汇总 ----------
    print(f"\n{'='*60}")
    print(f"结果: {passed} 通过, {failed} 失败")
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    asyncio.run(main())
