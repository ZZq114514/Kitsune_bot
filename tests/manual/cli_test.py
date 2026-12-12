# tests/manual/cli_test.py

"""
命令行手工测试：模拟用户输入，走 services → tools 的完整链路。

交互模式：
    python tests/manual/cli_test.py

单次查询：
    python tests/manual/cli_test.py /战队 spirit
    python tests/manual/cli_test.py /选手 donk

不依赖 QQ / botpy，只验证“用户输入 → service → 格式化回复”这条链路。
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from services import AmbiguousResult, get_team, get_player, ServiceResult
from plugins.tools import format_team, format_player
from models import Team, Player
import traceback

# 待消歧的查询（等价于 QQ 里那条待回复的会话）
_pending: AmbiguousResult | None = None

# ---------- 命令解析 ----------

def parse_command(line: str) -> tuple[str, str] | None:
    """把 '/战队 spirit' 解析成 ('team', 'spirit')。
    支持前缀：/战队 /team /选手 /player
    无法识别返回 None。
    """
    line = line.strip()
    if not line:
        return None

    parts = line.split(maxsplit=1)
    cmd = parts[0].lower()
    query = parts[1].strip() if len(parts) > 1 else ""

    if cmd in ("/战队", "/team"):
        return ("team", query)
    if cmd in ("/选手", "/player"):
        return ("player", query)
    return None


# ---------- 单条查询 ----------

async def query_team(query: str) -> str:
    if not query:
        return "请输入战队名，例如：/战队 spirit"

    try:
        result = await get_team(query)
    except Exception as e:
        traceback.print_exc()
        return f"查询异常"

    if result is None:
        return f"未找到战队：{query}"

    text = format_team(result.data)
    if result.stale:
        text += "\n⚠️ 当前为缓存数据，可能不是最新"
    return text


async def query_player(query: str) -> str:
    global _pending
    if not query:
        return "请输入选手 ID，例如：/选手 donk"

    try:
        result = await get_player(query)
    except Exception as e:
        traceback.print_exc()
        return f"查询异常"

    if isinstance(result, AmbiguousResult):
        _pending = result
        return format_ambiguity(result)

    _pending = None
    if result is None:
        return f"未找到选手：{query}"

    text = format_player(result.data)
    if result.stale:
        text += "\n⚠️ 当前为缓存数据，可能不是最新"
    return text


def format_ambiguity(result: AmbiguousResult) -> str:
    """编号列表，和 QQ 里下发的内容一致。"""
    lines = [f"查到多个叫 {result.query} 的选手，请回复数字选择："]
    for index, candidate in enumerate(result.candidates, 1):
        lines.append(f"{index}. {candidate.display}")
    return "\n".join(lines)


async def pick_candidate(number: int) -> str:
    """按编号继续查询，模拟 QQ 里"回复数字"这一步。"""
    global _pending
    result, _pending = _pending, None
    if result is None:
        return "没有待选择的查询"

    index = number - 1
    if not 0 <= index < len(result.candidates):
        _pending = result
        return f"编号超出范围，请回复 1~{len(result.candidates)}"

    chosen = result.candidates[index]
    detail = await get_player(result.query, page_name=chosen.title)
    return format_player(detail.data) if detail else "未找到该选手"


async def dispatch(cmd: str, query: str) -> str:
    if cmd == "team":
        return await query_team(query)
    if cmd == "player":
        return await query_player(query)
    return "未知指令"


# ---------- 交互式主循环 ----------

HELP_TEXT = """
可用指令：
  /战队 <名字>    查询战队，例如：/战队 spirit
  /选手 <ID>      查询选手，例如：/选手 donk
  /help           显示本帮助
  /quit           退出

提示：首次查询会请求 Liquipedia，可能较慢；之后命中缓存会很快。
      遇到重名选手会返回编号列表，直接回复数字即可继续查询。
"""


async def interactive_loop() -> None:
    print("酒狐bot CLI 测试")
    print(HELP_TEXT)

    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见。")
            return

        if not line:
            continue
        if line.lower() in ("/quit", "/exit", "quit", "exit"):
            print("再见。")
            return
        if line.lower() in ("/help", "help"):
            print(HELP_TEXT)
            continue

        # 有待消歧的查询时，先看这一行是不是编号
        if _pending is not None and line.isdigit():
            print(f"选择第 {line} 项...")
            reply = await pick_candidate(int(line))
            print("-" * 50)
            print(reply)
            print("-" * 50)
            continue

        parsed = parse_command(line)
        if parsed is None:
            print("无法识别的指令。输入 /help 查看用法。")
            continue

        cmd, query = parsed
        print(f"查询中（{cmd}: {query!r}）...")
        reply = await dispatch(cmd, query)
        print("-" * 50)
        print(reply)
        print("-" * 50)


# ---------- 单次查询模式 ----------

async def single_shot(line: str) -> int:
    parsed = parse_command(line)
    if parsed is None:
        print(f"无法识别的指令：{line!r}")
        return 1

    cmd, query = parsed
    reply = await dispatch(cmd, query)
    print(reply)
    return 0


# ---------- 入口 ----------

def main() -> int:
    if len(sys.argv) > 1:
        line = " ".join(sys.argv[1:])
        return asyncio.run(single_shot(line))

    asyncio.run(interactive_loop())
    return 0


if __name__ == "__main__":
    sys.exit(main())
