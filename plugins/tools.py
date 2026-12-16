"""
格式化：模型对象 → QQ 回复文本。
"""
import time

from models import Player, Team, RankingBoard
from maps import COUNTRY_OR_DISTRICT_MAP, REGION_MAP, SERVING_STATE, ROLE_EN_TO_ZH
from services.result import ServiceResult

_BOARD_REGION_CN = {
    "global": "世界",
    "europe": "欧洲",
    "americas": "美洲",
    "asia": "亚洲",
}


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
