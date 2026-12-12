# plugins/bot_client.py

"""botpy 指令处理：/战队、/选手，以及选手重名的编号选择流程。"""

from __future__ import annotations

import re

from botpy import BotAPI, logging
from botpy.message import Message
from botpy.ext.command_util import Commands

from models import Player
from services import (
    STATE_ACTIVE,
    STATE_EXPIRED,
    AmbiguitySession,
    AmbiguousResult,
    ServiceResult,
    get_player,
    get_team,
    pop_session,
    save_session,
    session_state,
)
from plugins.tools import format_player, format_team

_log = logging.get_logger()

# @ 机器人时消息里会带上 <@!123456> 这类标记，判断数字前先去掉
_MENTION_RE = re.compile(r"<@!?[\w-]+>")


def _session_key(message: Message) -> tuple[str, str]:
    """取消歧会话的键。

    频道消息有 channel_id / author.id，群消息只有 group_openid / author.member_openid，
    这里统一成 (频道, 用户)，两种场景都能用。
    """
    channel = (
        getattr(message, "channel_id", None)
        or getattr(message, "group_openid", None)
        or ""
    )
    author = getattr(message, "author", None)
    user = (
        getattr(author, "id", None)
        or getattr(author, "member_openid", None)
        or ""
    )
    return str(channel), str(user)


def _clean_text(message: Message) -> str:
    """去掉 @ 标记和首尾空白后的消息正文。"""
    return _MENTION_RE.sub("", message.content or "").strip()


async def _reply_player_result(
    message: Message,
    result: ServiceResult[Player] | None,
) -> None:
    """回复选手详情，失败回"未找到"。"""
    if result is None:
        await message.reply(content="未找到该选手")
        return

    text = format_player(result.data)
    if result.stale:
        text += "\n⚠️ 当前为缓存数据，可能不是最新"
    await message.reply(content=text)


async def _reply_ambiguity(message: Message, result: AmbiguousResult) -> None:
    """回复编号列表，并把候选存成待消歧会话。"""
    lines = [f"查到多个叫 {result.query} 的选手，请回复数字选择："]
    for index, candidate in enumerate(result.candidates, 1):
        lines.append(f"{index}. {candidate.display}")
    await message.reply(content="\n".join(lines))

    channel_id, user_id = _session_key(message)
    save_session(
        channel_id,
        user_id,
        AmbiguitySession(
            entity_type=result.entity_type,
            query=result.query,
            candidates=result.candidates,
        ),
    )


async def _handle_choice(message: Message, session: AmbiguitySession, text: str) -> bool:
    """把用户回的数字换成候选页面继续查；不是数字返回 False。"""
    if not text.isdigit():
        return False

    index = int(text) - 1
    if not 0 <= index < len(session.candidates):
        await message.reply(content=f"编号超出范围，请回复 1~{len(session.candidates)}")
        return True

    chosen = session.candidates[index]
    result = await get_player(session.query, page_name=chosen.title)
    await _reply_player_result(message, result)   # 带了 page_name，不会再是歧义结果
    return True


@Commands("/战队")
async def team_command(api: BotAPI, message: Message, params: str = None):
    '''处理 /战队 指令'''
    query = params.strip() if params else ""
    if not query:
        _log.info(params)
        await message.reply(content="请输入正确的战队名，例如：/战队 spirit")
        return True

    result = await get_team(query)
    if result is None:
        _log.info(params)
        await message.reply(content=f"未找到战队：{query}")
        return True

    text = format_team(result.data)
    if result.stale:
        text += "\n当前为缓存数据，可能不准确"
    _log.info(params)
    await message.reply(content=text)
    return True


@Commands("/选手")
async def player_command(api: BotAPI, message: Message, params: str = None):
    '''处理 /选手 指令：重名时先让用户回数字选择，再查详情'''
    query = params.strip() if params else ""
    if not query:
        _log.info(params)
        await message.reply(content="请输入选手ID，例如：/选手 donk")
        return True

    channel_id, user_id = _session_key(message)
    state = session_state(channel_id, user_id)

    # 进入消歧第二阶段：这条 /选手 2 是在选候选
    if state == STATE_ACTIVE:
        session = pop_session(channel_id, user_id)
        if session is not None and session.entity_type == "player":
            if await _handle_choice(message, session, query):
                return True
        # 不是数字 → 丢掉旧会话，按新的普通查询处理
    elif state == STATE_EXPIRED and query.isdigit():
        await message.reply(content="会话已过期，请重新查询")
        return True

    result = await get_player(query)
    if isinstance(result, AmbiguousResult):
        _log.info(params)
        await _reply_ambiguity(message, result)
        return True

    _log.info(params)
    await _reply_player_result(message, result)
    return True


async def ambiguity_reply_handler(api: BotAPI, message: Message) -> bool:
    """处理消歧的"裸数字"回复。

    botpy 的 @Commands 只在消息里出现指令字符串时才触发，
    用户直接回一个 "2" 不会命中任何指令，所以 bot.py 里把它排在指令处理器前面。
    """
    channel_id, user_id = _session_key(message)
    if session_state(channel_id, user_id) != STATE_ACTIVE:
        return False

    text = _clean_text(message)
    if not text.isdigit():
        return False

    session = pop_session(channel_id, user_id)
    if session is None or session.entity_type != "player":
        return False

    _log.info(text)
    return await _handle_choice(message, session, text)
