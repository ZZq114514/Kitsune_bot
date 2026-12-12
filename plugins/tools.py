"""
格式化：模型对象 → QQ 回复文本。
"""
from models import Player, Team
from maps import COUNTRY_OR_DISTRICT_MAP, REGION_MAP, SERVING_STATE, ROLE_EN_TO_ZH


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