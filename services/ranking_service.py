from api_client.liquipedia import fetch_page_html
from parsers.ranking_parser import parse_rankings_page
from cache.file_cache import get_cached, get_cached_ignore_ttl, set_cached
from models import RankingBoard

PAGE = "Valve_Regional_Standings"
TTL_RANKINGS = 24 * 3600          # 排名一天更新一次，缓存 1 天足够

async def get_rankings_board(region: str) -> RankingBoard | None:
    """获取单个赛区的排名榜单。region: 'global' / 'europe' / 'americas' / 'asia'。"""
    cache_key = f"rankings:{region}"
    cached = get_cached(cache_key, TTL_RANKINGS)
    if isinstance(cached, dict):
        return RankingBoard.from_dict(cached)

    html = await fetch_page_html(PAGE)
    if html is None:
        stale = get_cached_ignore_ttl(cache_key)
        if isinstance(stale, dict):
            return RankingBoard.from_dict(stale)
        return None

    boards = parse_rankings_page(html)
    for board in boards:
        set_cached(f"rankings:{board.region}", board.to_dict())

    for board in boards:
        if board.region == region:
            return board
    return None