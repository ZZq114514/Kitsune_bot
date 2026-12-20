# tests/unit/test_bot_client.py

"""指令层的单元测试：消歧面板（Markdown + 按钮）、按钮回调、数字回复。

不连 QQ：用假 message 对象记录 reply 的 kwargs。
"""

import sys
import types
from pathlib import Path
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

import unittest

from models import Player
from plugins import bot_client
from resolvers.liquipedia_resolver import PageCandidate
from services import (
    AmbiguitySession,
    AmbiguousResult,
    ServiceResult,
    clear_sessions,
    has_session,
    save_session,
)


class _FakeGuildMessage:
    """频道消息：有 channel_id / author.id。"""

    def __init__(self, content, channel_id="channel-1", user_id="user-1",
                 fail_markdown=False):
        self.content = content
        self.channel_id = channel_id
        self.author = types.SimpleNamespace(id=user_id)
        self.calls: list[dict] = []
        self.fail_markdown = fail_markdown

    async def reply(self, **kwargs):
        if self.fail_markdown and "markdown" in kwargs:
            raise RuntimeError("304036 无Markdown权限")
        self.calls.append(kwargs)
        return {"id": "msg-1"}


class _FakeGroupMessage:
    """群消息：只有 group_openid / author.member_openid，和真实 SDK 一致。"""

    def __init__(self, content, group_openid="group-1", member_openid="member-1",
                 fail_markdown=False):
        self.content = content
        self.group_openid = group_openid
        self.author = types.SimpleNamespace(member_openid=member_openid)
        self.calls: list[dict] = []
        self.fail_markdown = fail_markdown

    async def reply(self, **kwargs):
        if self.fail_markdown and "markdown" in kwargs:
            raise RuntimeError("304036 无Markdown权限")
        self.calls.append(kwargs)
        return {"id": "msg-1"}


def _zero_result() -> AmbiguousResult:
    return AmbiguousResult("zero", "player", [
        PageCandidate("Zero", "Zero（斯洛伐克，退役）"),
        PageCandidate("Zero (Li Junqi)", "Zero (Li Junqi)（中国，现役）"),
        PageCandidate("Zero (Su Jingshen)", "Zero (Su Jingshen)（TYLOO，中国，现役）"),
    ])


class TestAmbiguityPanel(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        clear_sessions()

    async def test_group_panel_is_markdown_with_buttons(self):
        msg = _FakeGroupMessage("/选手 zero")

        await bot_client._reply_ambiguity(msg, _zero_result())

        self.assertEqual(len(msg.calls), 1)
        payload = msg.calls[0]
        self.assertEqual(payload["msg_type"], 2)       # 群聊 markdown 必须带 msg_type=2
        self.assertNotIn("content", payload)           # 传了 markdown，content 必须为空
        self.assertIn("## 查到多个叫 zero 的选手", payload["markdown"]["content"])
        self.assertIn("3. Zero (Su Jingshen)", payload["markdown"]["content"])

        buttons = payload["keyboard"]["content"]["rows"][0]["buttons"]
        self.assertEqual([b["render_data"]["label"] for b in buttons], ["1", "2", "3"])
        self.assertEqual(buttons[1]["action"]["type"], 2)            # 指令按钮
        self.assertEqual(buttons[1]["action"]["data"], "/选手 #Zero (Li Junqi)")

    async def test_channel_panel_has_no_msg_type(self):
        msg = _FakeGuildMessage("/选手 zero")

        await bot_client._reply_ambiguity(msg, _zero_result())

        payload = msg.calls[0]
        self.assertNotIn("msg_type", payload)
        self.assertIn("markdown", payload)
        self.assertIn("keyboard", payload)

    async def test_panel_falls_back_to_text_without_markdown_permission(self):
        msg = _FakeGuildMessage("/选手 zero", fail_markdown=True)

        await bot_client._reply_ambiguity(msg, _zero_result())

        self.assertEqual(len(msg.calls), 1)
        self.assertIn("请回复数字选择", msg.calls[0]["content"])
        self.assertIn("2. Zero (Li Junqi)", msg.calls[0]["content"])

    async def test_session_saved_even_when_fallback(self):
        msg = _FakeGroupMessage("/选手 zero", fail_markdown=True)

        await bot_client._reply_ambiguity(msg, _zero_result())

        self.assertTrue(has_session("group-1", "member-1"))


class TestPlayerCommand(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        clear_sessions()

    @patch("plugins.bot_client.get_player", new_callable=AsyncMock)
    async def test_button_command_queries_page_directly(self, mock_get):
        """按钮 data 是 "/选手 #<页面名>"，直接按页面名查，不需要先有会话。"""
        msg = _FakeGuildMessage("/选手 #Zero (Li Junqi)")
        mock_get.return_value = ServiceResult(data=Player(id="Zero (Li Junqi)"))

        handled = await bot_client.player_command(api=None, message=msg)

        self.assertTrue(handled)
        mock_get.assert_awaited_once_with(
            "Zero (Li Junqi)", page_name="Zero (Li Junqi)"
        )
        self.assertIn("Zero (Li Junqi)", msg.calls[-1]["content"])

    @patch("plugins.bot_client.get_player", new_callable=AsyncMock)
    async def test_button_works_in_group(self, mock_get):
        msg = _FakeGroupMessage("/选手 #Zero (Su Jingshen)")
        mock_get.return_value = ServiceResult(data=Player(id="Zero (Su Jingshen)"))

        handled = await bot_client.player_command(api=None, message=msg)

        self.assertTrue(handled)
        mock_get.assert_awaited_once_with(
            "Zero (Su Jingshen)", page_name="Zero (Su Jingshen)"
        )

    @patch("plugins.bot_client.get_player", new_callable=AsyncMock)
    async def test_number_reply_still_works(self, mock_get):
        """老的数字回复流程保留：用会话里的 query + 第 N 个候选。"""
        save_session(
            "channel-1",
            "user-1",
            AmbiguitySession("player", "zero", _zero_result().candidates),
        )
        msg = _FakeGuildMessage("/选手 2")
        mock_get.return_value = ServiceResult(data=Player(id="Zero (Li Junqi)"))

        handled = await bot_client.player_command(api=None, message=msg)

        self.assertTrue(handled)
        mock_get.assert_awaited_once_with("zero", page_name="Zero (Li Junqi)")


if __name__ == "__main__":
    unittest.main(verbosity=2)
