import asyncio
import httpx

BASE = "https://esports-data.5eplaycdn.com/v1/api/csgo"

async def fetch_recent_matches(page=1, limit=20, game_status=2):
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(
            f"{BASE}/matches",
            params={"page": page, "limit": limit, "game_status": game_status},
        )
        r.raise_for_status()
        return r.json()["data"]["matches"]

async def fetch_match_detail(match_id: str):
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(f"{BASE}/matches/{match_id}/data")
        r.raise_for_status()
        return r.json()["data"]

async def main():
    # 1. 测试比赛列表
    print("=== 测试 fetch_recent_matches ===")
    matches = await fetch_recent_matches(page=1, limit=5, game_status=2)
    print(f"拿到 {len(matches)} 条比赛")
    if not matches:
        print("该 game_status 下当前无数据，试试 game_status=1 或 0")
        return

    for m in matches:
        info = m["mc_info"]
        print(f"  id={info['id']}  plan_ts={info['plan_ts']}  format={info['format']}  grade={info['grade']}")

    # 2. 用第一条比赛的 id 测试详情接口
    match_id = matches[0]["mc_info"]["id"]
    print(f"\n=== 测试 fetch_match_detail，match_id={match_id} ===")
    detail = await fetch_match_detail(match_id)
    print("详情接口返回成功，顶层字段：", list(detail.keys())[:10])

    # 想看完整结构就取消下面这行的注释
    import json; print(json.dumps(detail, ensure_ascii=False, indent=2)[:3000])

if __name__ == "__main__":
    asyncio.run(main())