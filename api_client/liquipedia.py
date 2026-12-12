from typing import Optional, Any

import httpx

from ._http import make_client
import asyncio

BASE = "https://liquipedia.net/counterstrike/api.php"

async def fetch_page_html(page: str, section: int | None = None) -> Optional[str]:
    '''获取页面(或者章节)的渲染HTML
    对应action=parse&prop=text 失败返回None
    '''
    params = {
        "action": "parse",
        "page": page,
        "prop": "text",
        "format": "json",
    }
    if section is not None:
        params["section"] = section

    try:
        async with make_client() as client:
            r = await _get_with_retry(client, BASE, params)
            r.raise_for_status()
            data = r.json()
    except (httpx.HTTPError, ValueError) as e:
        print(f"[search_page] {type(e).__name__}: {e}")   # 临时，定位后改成 logging
        return None

    if "error" in data:
        return None
    return data.get("parse", {}).get("text", {}).get("*")

async def search_page(query: str, limit: int = 10) -> Optional[list[dict[str,Any]]]:
    """全文搜索页面，返回[{title,pageid,snippet}, ...]
    对于 action=query&list=search 失败返回None"""

    params = {
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srlimit": limit,
        "format": "json",
    }

    try:
        async with make_client() as client:
            r = await _get_with_retry(client, BASE, params)
            r.raise_for_status()
            data = r.json()
    except (httpx.HTTPError, ValueError) as e:
        print(f"[search_page] {type(e).__name__}: {e}")   # 临时，定位后改成 logging
        return None

    return data.get("query", {}).get("search")

async def _get_with_retry(client, url, params, retries=3, delay=2.0):
    """ConnectTimeout 自动重试，其他异常直接抛。"""
    last_exc = None
    for attempt in range(retries):
        try:
            return await client.get(url, params=params)
        except httpx.ConnectTimeout as e:
            last_exc = e
            if attempt < retries - 1:
                await asyncio.sleep(delay)
    raise last_exc