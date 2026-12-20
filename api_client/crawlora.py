from botpy.ext.cog_yaml import read
import httpx
from ._http import get_client

from typing import Optional, Any
import os
from datetime import datetime


config = read(os.path.join(os.path.dirname(__file__), "api_config.yaml"))
API_KEY = config["crawlora_api_key"]

HEADERS = {
    "x-api-key": API_KEY,
    "Accept-Encoding": "gzip",
}
BASE = "https://api.crawlora.net/api/v1"

async def fetch_matches(
        date_str: str,
        tier: str = "s",
        limit: int = 20,
) -> Optional[dict[str,Any]]:
    """拉取指定时间(UTC)的所有S级别的cs2比赛
    Args:
        date_str: UTC 日期，格式 YYYY-MM-DD
        tier: 赛事等级，单值 's'/'a'/'b'/'c'/'d'
    Returns:
        完整的data 对象(包含 matches 数组); 失败返回 None
        """
    params = {
        "game": "cs2",
        "tier": tier,
        "from": date_str,
        "to": date_str,
        "limit": limit,
    }

    client = get_client()
    try:
        r = await client.get(
            f"{BASE}/bo3/match-history",
            headers=HEADERS,
            params=params,
        )
        r.raise_for_status()
        payload = r.json()
    except (httpx.HTTPError, ValueError) as e:
        print(f"[crawlora] {type(e).__name__}: {e}")
        return None

    if payload.get("code") != 200:
        print(f"[crawlora]业务错误：{payload.get('msg')}")
        return None

    return payload.get("data")