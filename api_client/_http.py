from __future__ import annotations

import httpx

USER_AGENT = "KitsuneBot/1.0 (QQ CS2 community bot; contact: ZZq13362453130@163.com)"

DEFAULT_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept-Encoding": "gzip",
}

DEFAULT_TIMEOUT = httpx.Timeout(connect=5.0,read=20.0,write=10.0,pool=5.0)

def make_client() -> httpx.AsyncClient:
    """创建一个配置好的AsyncClient。调用者负责 close/ async with"""

    return httpx.AsyncClient(
        headers=DEFAULT_HEADERS,
        timeout=DEFAULT_TIMEOUT,
        follow_redirects=True,
    )