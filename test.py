import asyncio
from resolvers.liquipedia_resolver import resolve_page_candidates
from services import get_player

async def main():
    candidates = await resolve_page_candidates("zero", "player")
    print("候选数:", len(candidates))
    for c in candidates:
        print(" ", c.title, "→", c.display)

    if len(candidates) > 1:
        chosen = candidates[1].title
        result = await get_player("zero", page_name=chosen)
        print("from_cache:", result.from_cache)   # 期望 True（_build_display 已写穿）

asyncio.run(main())