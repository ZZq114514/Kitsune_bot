# services/ambiguity_session.py

"""待消歧会话：用户看到编号列表后、回复数字之前的这段时间里，先把候选记住。

会话只放内存（进程重启即丢），键是 (channel_id, user_id)，所以多人同时消歧
互不干扰；超过 SESSION_TTL 秒自动作废，避免用户几分钟后回个数字还串到旧查询。
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from resolvers.liquipedia_resolver import PageCandidate

# 会话有效期（秒）
SESSION_TTL = 120

# 会话状态：供上层区分"没有会话"和"会话过期了"
STATE_MISSING = "missing"
STATE_EXPIRED = "expired"
STATE_ACTIVE = "active"

_SESSIONS: dict[tuple[str, str], "AmbiguitySession"] = {}


@dataclass
class AmbiguitySession:
    """一次等待用户选编号的查询。"""

    entity_type: str                 # "player" / "team"
    query: str                       # 用户原始输入，选中后用它重查
    candidates: list[PageCandidate]  # 候选列表，顺序即展示顺序
    created_at: float = field(default_factory=time.time)

    def is_expired(self, now: float | None = None) -> bool:
        """超过 SESSION_TTL 秒即过期。"""
        current = time.time() if now is None else now
        return current - self.created_at > SESSION_TTL


def _key(channel_id: str, user_id: str) -> tuple[str, str]:
    return (str(channel_id), str(user_id))


def _purge() -> None:
    """清掉所有已过期的会话，避免字典无限增长。"""
    now = time.time()
    for key in [k for k, s in _SESSIONS.items() if s.is_expired(now)]:
        _SESSIONS.pop(key, None)


def save_session(
    channel_id: str,
    user_id: str,
    session: AmbiguitySession,
) -> None:
    """记录（或覆盖）一条待消歧会话。"""
    _purge()
    _SESSIONS[_key(channel_id, user_id)] = session


def pop_session(channel_id: str, user_id: str) -> AmbiguitySession | None:
    """取出并删除会话；不存在或已过期返回 None。"""
    session = _SESSIONS.pop(_key(channel_id, user_id), None)
    if session is None or session.is_expired():
        return None
    return session


def has_session(channel_id: str, user_id: str) -> bool:
    """是否有一条仍然有效的会话。"""
    return session_state(channel_id, user_id) == STATE_ACTIVE


def session_state(channel_id: str, user_id: str) -> str:
    """返回 missing / expired / active。

    顺手删掉过期记录，所以 expired 只会返回一次——上层据此决定
    是提示"会话已过期"还是直接当普通查询处理。
    """
    key = _key(channel_id, user_id)
    session = _SESSIONS.get(key)
    if session is None:
        return STATE_MISSING
    if session.is_expired():
        _SESSIONS.pop(key, None)
        return STATE_EXPIRED
    return STATE_ACTIVE


def clear_sessions() -> None:
    """清空全部会话（测试用）。"""
    _SESSIONS.clear()
