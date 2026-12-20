from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class Streamer:
    name: str
    platform: str
    room_id: Optional[str] = None

STREAMERS: list[Streamer] = [
    # ---------------- Bilibili ----------------
    Streamer("CSGO赛事官方", "bilibili", "35"),
    Streamer("CS-advent", "bilibili", "1883358196"),
    Streamer("斋藤飞鸟子", "bilibili", "1957095"),        # UID 15660608，room_id 待补
    Streamer("卡比同学", "bilibili", "10129169"),
    Streamer("不会沙鹰的珏宝", "bilibili", "22628755"),
    Streamer("不问深冬CS2","bilibili", "7450133"),
    Streamer("幽灵大官人","bilibili", "846869"),
    # ---------------- 斗鱼 ----------------
    Streamer("玩机器", "douyu", "6657"),
    Streamer("冬瓜强", "douyu", "63136"),
    Streamer("QUQU", "douyu", "5232"),

    # ---------------- 虎牙 ----------------
    Streamer("DANKING", "huya", "10188"),
    Streamer("CSBOY", "huya", "123321"),
    Streamer("CSBOY-Mo", "huya", "321123"),
    Streamer("盛世-莱昂凯SHYEARKMIU", "huya", "314957"),
    Streamer("哲易直胡说", "huya", "640056"),
]