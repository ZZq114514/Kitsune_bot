"""
格式化：模型对象 → QQ 回复文本。
"""
import time

from models import Player, Team
from maps import COUNTRY_OR_DISTRICT_MAP, REGION_MAP, SERVING_STATE, ROLE_EN_TO_ZH
from services.result import ServiceResult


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