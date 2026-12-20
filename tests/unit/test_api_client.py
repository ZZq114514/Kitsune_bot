# tests/unit/test_api_client.py

"""api_client 单元测试：重定向跟随与返回值形状（不发真实请求）。"""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

import unittest

from api_client.liquipedia import fetch_page, fetch_page_html


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self._payload


def _fake_client(payload: dict) -> MagicMock:
    client = MagicMock()
    client.get = AsyncMock(return_value=_FakeResponse(payload))
    return client


class TestFetchPage(unittest.IsolatedAsyncioTestCase):
    async def test_follows_redirect_and_returns_canonical_title(self):
        """Danking 是重定向页：要带 redirects=1，并返回展开后的页面名。"""
        payload = {"parse": {"title": "DANK1NG", "text": {"*": "<html>ok</html>"}}}
        client = _fake_client(payload)

        with patch("api_client.liquipedia.get_client", return_value=client):
            title, html = await fetch_page("Danking")

        self.assertEqual(title, "DANK1NG")
        self.assertEqual(html, "<html>ok</html>")

        params = client.get.await_args.kwargs["params"]
        self.assertEqual(params["redirects"], "1")
        self.assertEqual(params["page"], "Danking")

    async def test_api_error_returns_none_pair(self):
        payload = {"error": {"code": "missingtitle", "info": "no such page"}}
        client = _fake_client(payload)

        with patch("api_client.liquipedia.get_client", return_value=client):
            self.assertEqual(await fetch_page("Nope"), (None, None))

    async def test_fetch_page_html_returns_html_only(self):
        payload = {"parse": {"title": "DANK1NG", "text": {"*": "<html>ok</html>"}}}
        client = _fake_client(payload)

        with patch("api_client.liquipedia.get_client", return_value=client):
            self.assertEqual(await fetch_page_html("Danking"), "<html>ok</html>")


if __name__ == "__main__":
    unittest.main(verbosity=2)
