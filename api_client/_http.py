from __future__ import annotations

import httpx

USER_AGENT = "KitsuneBot/1.0 (QQ CS2 community bot; contact: ZZq13362453130@163.com)"

DEFAULT_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept-Encoding": "gzip",
}

DEFAULT_TIMEOUT = httpx.Timeout(connect=5.0,read=20.0,write=10.0,pool=5.0)

_client: httpx.AsyncClient | None = None


def get_client() -> httpx.AsyncClient:
    """创建一个配置好的AsyncClient。调用者负责 close/ async with"""
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(
            headers=DEFAULT_HEADERS,
            timeout=DEFAULT_TIMEOUT,
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
            follow_redirects=True,
        )
    return _client

async def close_client() -> None:
    '''退出进程调用'''
    global _client
    if _client is not None and not _client.is_closed:
        await _client.aclose()
    _client = None
