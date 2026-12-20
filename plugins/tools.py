"""
格式化：模型对象 → QQ 回复文本。
"""
import time
from datetime import datetime, timezone, timedelta

from models import Player, Team, RankingBoard, Match, MatchTeam
from maps import COUNTRY_OR_DISTRICT_MAP, REGION_MAP, SERVING_STATE, ROLE_EN_TO_ZH
from maps.streamers import Streamer
from resolvers.liquipedia_resolver import PageCandidate
from services.living_service import LiveEntry
from services.result import AmbiguousResult, ServiceResult

_BOARD_REGION_CN = {
    "global": "世界",
    "europe": "欧洲",
    "americas": "美洲",
    "asia": "亚洲",
}

_CST = timezone(timedelta(hours=8))

_PLATFORM_CN = {"bilibili": "B站", "douyu": "斗鱼", "huya": "虎牙"}
_PLATFORM_ORDER = ("douyu", "huya", "bilibili")

def format_data_age(fetched_at: float | None, now: float | None = None) -> str:
    """把抓取时间说成人话："刚刚" / "35 分钟前" / "3 小时前" / "2 天前"。

    fetched_at 为 None（这次刚拉的新数据）返回空串，不打扰用户。
    """
    if not fetched_at:
        return ""
    seconds = max(0.0, (time.time() if now is None else now) - fetched_at)
    if seconds < 60:
        return "刚刚"
    minutes = int(seconds // 60)
    if minutes < 60:
        return f"{minutes} 分钟前"
    hours = minutes // 60
    if hours < 24:
        return f"{hours} 小时前"
    return f"{hours // 24} 天前"


def with_freshness(text: str, result: ServiceResult) -> str:
    """补一行数据新鲜度：缓存命中标「更新于 X 前」，请求失败回落的加警告。"""
    age = format_data_age(result.fetched_at)
    if result.stale:
        suffix = f"（{age}）" if age else ""
        return text + f"\n⚠️ 当前为缓存数据{suffix}，可能不是最新"
    if not age:
        return text
    if age == "刚刚":
        return text + "\n🕒 数据刚刚更新"
    return text + f"\n🕒 数据更新于 {age}"


def format_team(team: Team) -> str:
    lines = [f"🏆 {team.name}"]

    if team.region:
        region = REGION_MAP.get(team.region, team.region)
        lines.append(f"赛区：{region}")
    if team.igl:
        names = "、".join(p.name for p in team.igl if p.name)
        if names:
            lines.append(f"指挥：{names}")
    if team.coaches:
        names = "、".join(p.name for p in team.coaches if p.name)
        if names:
            lines.append(f"教练：{names}")
    if team.roster:
        ids = "、".join(m.id for m in team.roster if m.id)
        if ids:
            lines.append(f"当前阵容：{ids}")
    if team.created:
        lines.append(f"建队时间：{team.created}")

    return "\n".join(lines)


def format_player(player: Player) -> str:
    lines = [f"👤 {player.id}"]

    if player.name:
        romanized = (player.romanized_name or "").strip()
        if romanized and romanized != player.name:
            lines.append(f"真名：{player.name}（{romanized}）")
        else:
            lines.append(f"真名：{player.name}")
    if player.countries:
        names = " / ".join(
            COUNTRY_OR_DISTRICT_MAP.get(country, country)
            for country in player.countries
        )
        lines.append(f"籍贯：{names}")
    if player.birth_date:
        if player.age is not None:
            lines.append(f"生日：{player.birth_date}（{player.age} 岁）")
        else:
            lines.append(f"生日：{player.birth_date}")
    if player.status:
        state = SERVING_STATE.get(player.status.lower(), player.status)
        lines.append(f"状态：{state}")
    if player.team:
        lines.append(f"所属队伍：{player.team}")
    if player.roles:
        roles = " / ".join(ROLE_EN_TO_ZH.get(r.lower(), r) for r in player.roles)
        lines.append(f"角色：{roles}")

    return "\n".join(lines)

def _short_team(name: str, max_len: int = 12) -> str:
    """队名超长截断，保留可读性。"""
    if len(name) <= max_len:
        return name
    return name[: max_len - 1] + "…"

def format_ranking_board(board: RankingBoard, limit: int = 20) -> str:
    """单行紧凑格式，适配 QQ 窄屏。"""
    region_cn = _BOARD_REGION_CN.get(board.region, board.region)
    lines = [f"🏆 Valve {region_cn} VRS 排名"]

    meta = []
    if board.updated_at:
        meta.append(f"更新 {board.updated_at}")
    if board.major_slots > 0:
        meta.append(f"Major 前 {board.major_slots}")
    if meta:
        lines.append(" · ".join(meta))
    lines.append("")

    # 默认展示条数：区域榜看晋级线附近，全球榜看前 15
    if limit is None:
        limit = (board.major_slots + 5) if board.major_slots > 0 else 15

    for e in board.entries[:limit]:
        rank = f"{e.rank}."
        team = _short_team(e.team_name)

        if e.points is not None:
            pts = f"{e.points:.0f}"
        else:
            pts = "N/A"

        parts = [rank, team, pts]

        if board.major_slots > 0:
            parts.append("✅" if e.rank <= board.major_slots else "❌")
        elif e.region:
            parts.append(e.region)

        lines.append(" ".join(parts))

    total = len(board.entries)
    if total > limit:
        lines.append(f"... 共 {total} 队，仅展示前 {limit}")

    lines.append("")
    lines.append(f"数据来源：{board.source}")
    return "\n".join(lines)

def _format_time(iso: str, utc_date: str) -> str:
    '''ISO UTC -> "HH:MM" 或 "次日 HH:MM"(相对于 utc_date 判断跨天) '''
    if not iso:
        return ""
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return iso

    bjt = dt.astimezone(_CST)
    if bjt.strftime("%Y-%m-%d") == utc_date:
        return bjt.strftime("%H:%M")
    return f"次日 {bjt.strftime("%H:%M")}"

def _status_prefix(status: str) -> str:
    """状态前缀，宽度大致相同的符号。"""
    if status == "live":
        return "🔴 "
    if status in ("finished", "defwin"):
        return "✓ "
    return "  "

def _format_match_line(m: Match, date_str: str) -> str:
    '''单场比赛排行(无赛事名)'''
    t1,t2 = m.teams[0], m.teams[1]
    prefix = _status_prefix(m.status)
    time_str = _format_time(m.start_time, date_str)

    if m.status in ("finished", "defwin", "live") and t1.score is not None and t2.score is not None:
        vs = f"{_short_team(t1.name)} {t1.score}-{t2.score} {_short_team(t2.name)}"
    else:
        vs = f"{_short_team(t1.name)} vs {_short_team(t2.name)}"

    bo = f"BO{m.best_of}" if m.best_of else ""

    parts = [prefix + time_str, vs]
    if bo:
        parts.append(bo)
    return " ".join(parts)

def format_schedule(matches: list[Match], date_str: str) -> str:
    """今日 S 级赛程。date_str 是 UTC 日期 YYYY-MM-DD。"""
    date_md = date_str[5:] if len(date_str) >= 10 else date_str
    lines = [f"📅 今日 S 级赛程 · {date_md}", ""]

    if not matches:
        lines.append("今日无 S 级赛事")
        lines.append("试试 /living 看看主播在播什么")
        return "\n".join(lines)

    # 排序：live 优先 → upcoming 按时间 → finished 按时间
    def sort_key(m: Match):
        if m.status == "live":
            return (0, m.start_time)
        if m.status == "upcoming":
            return (1, m.start_time)
        return (2, m.start_time)

    ordered = sorted(matches, key=sort_key)

    lines.append(f"共 {len(matches)} 场")
    lines.append("")

    for m in ordered:
        lines.append(_format_match_line(m, date_str))
        if m.tournament_name:
            lines.append(f"   {m.tournament_name}")
        lines.append("")

    # 去掉末尾空行
    while lines and lines[-1] == "":
        lines.pop()

    lines.append("")
    lines.append("数据来源：BO3.gg")
    return "\n".join(lines)

def format_livings(entries: list[LiveEntry]) -> str:
    """正在直播的CS2主播"""
    live = [e for e in entries if e.is_live]
    if not live:
        return "🔴 当前没有 CS2 主播在直播\n\n可以等等，或者 /赛程 看看今天又什么S级别赛事"

    lines = [f"🔴 正在直播的 CS2主播 ({len(live)})"]
    lines.append("-"*30)

    for platform in _PLATFORM_ORDER:
        group = [e for e in live if e.streamer.platform == platform]
        if not group:
            continue
        lines.append(f"【{_PLATFORM_CN.get(platform, platform)}】")
        for e in group:
            lines.append(f" {e.streamer.name}")
        lines.append("-"*30)
    return "\n".join(lines)


# ---------- 重名消歧面板 ----------

def format_ambiguity_text(result: AmbiguousResult) -> str:
    """纯文本编号列表：Markdown / 按钮不可用时的兜底。"""
    lines = [f"查到多个叫 {result.query} 的选手，请回复数字选择："]
    for index, candidate in enumerate(result.candidates, 1):
        lines.append(f"{index}. {candidate.display}")
    return "\n".join(lines)


def format_ambiguity_markdown(result: AmbiguousResult) -> str:
    """消歧面板的 Markdown 正文（QQ 支持标题 / 有序列表）。"""
    lines = [f"## 查到多个叫 {result.query} 的选手", ""]
    lines.append("点击下方按钮直接选择；也可以回复数字（120 秒内有效）：")
    lines.append("")
    for index, candidate in enumerate(result.candidates, 1):
        lines.append(f"{index}. {candidate.display}")
    return "\n".join(lines)


def build_choice_keyboard(candidates: list[PageCandidate]) -> dict:
    """选项按钮：指令按钮（action.type=2），点击后自动 @机器人 并填入 /选手 #页面名。

    页面名直接写进 data，不依赖消歧会话，晚点再点也不会提示“会话已过期”。
    """
    buttons = [
        {
            "id": f"cand_{index}",
            "render_data": {
                "label": str(index),        # 按钮文字最多 10 字符
                "visited_label": str(index),
                "style": 1,                 # 蓝色线框
            },
            "action": {
                "type": 2,                  # 2 = 指令按钮：自动 @机器人 + 填入 data
                "permission": {"type": 2},  # 所有人可点
                "data": f"/选手 #{candidate.title}",
                "enter": True,              # 单聊下直接发送；群聊会填入输入框
                "reply": False,
            },
        }
        for index, candidate in enumerate(candidates, 1)
    ]
    rows = [{"buttons": buttons[i:i + 5]} for i in range(0, len(buttons), 5)]
    return {"content": {"rows": rows}}

