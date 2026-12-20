# tests/debug/diagnose_5eplay.py

"""调试脚本：探查 5EPlay 的搜索 / 选手详情 / 战队排名接口，打印原始响应结构。

用法：
    python tests/debug/diagnose_5eplay.py

注意：脚本一执行就会发网络请求（模块级代码），不属于自动化测试。
"""

import httpx
import json

BASE_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://event.5eplay.com/",
    "Origin": "https://event.5eplay.com",
    "Content-Type": "application/json",
}

def log_section(title):
    print(f"\n{'='*70}\n{title}\n{'='*70}")

def try_request(method, url, **kwargs):
    """发送请求，返回 (status_code, json_or_text)"""
    try:
        r = httpx.request(method, url, headers=BASE_HEADERS, timeout=15, **kwargs)
        print(f"{method} {url}  ->  {r.status_code}")
        try:
            return r.status_code, r.json()
        except Exception:
            return r.status_code, r.text[:500]
    except Exception as e:
        print(f"{method} {url}  ->  异常: {type(e).__name__}: {e}")
        return None, None


# ---------- 1. 选手搜索 ----------
log_section("1. 选手搜索：https://app.5eplay.com/api/csgo/data/search")

SEARCH_URL = "https://app.5eplay.com/api/csgo/data/search"

# 尝试 A：POST + JSON {"keyword": "JamYoung"}
status, data = try_request("POST", SEARCH_URL, json={"keyword": "JamYoung"})
if status == 200:
    print("✅ POST + {'keyword': ...} 成功")
    print(json.dumps(data, ensure_ascii=False, indent=2)[:2000])

# 尝试 B：POST + JSON {"search": "JamYoung"}（另一个常见字段名）
if status != 200:
    status, data = try_request("POST", SEARCH_URL, json={"search": "JamYoung"})
    if status == 200:
        print("✅ POST + {'search': ...} 成功")
        print(json.dumps(data, ensure_ascii=False, indent=2)[:2000])

# 尝试 C：POST + form-data
if status != 200:
    status, data = try_request("POST", SEARCH_URL, data={"keyword": "JamYoung"})
    if status == 200:
        print("✅ POST + form-data 成功")
        print(json.dumps(data, ensure_ascii=False, indent=2)[:2000])


# ---------- 2. 选手详情 ----------
log_section("2. 选手详情：https://ya-api-app.5eplay.com/v0/mars/api/csgo/data/player_home")

PLAYER_HOME = "https://ya-api-app.5eplay.com/v0/mars/api/csgo/data/player_home"
# 用搜索结果里的真实 player_id 替换，如果不知道，先用占位符
PLAYER_ID = "11814738gjdwn7"

# 尝试 A：POST + JSON {"player_id": ...}
status, data = try_request("POST", PLAYER_HOME, json={"player_id": PLAYER_ID})
if status == 200:
    print("✅ POST + JSON 成功")
    print(json.dumps(data, ensure_ascii=False, indent=2)[:3000])

# 尝试 B：GET + query params（你原来的方式，已知会 404，这里留作对照）
if status != 200:
    status, data = try_request("GET", PLAYER_HOME, params={"player_id": PLAYER_ID})
    if status == 200:
        print("✅ GET 竟然成功了（意外）")
        print(json.dumps(data, ensure_ascii=False, indent=2)[:3000])

# 尝试 C：POST + query params（方法 POST，参数在 URL 上）
if status != 200:
    status, data = try_request("POST", PLAYER_HOME, params={"player_id": PLAYER_ID})
    if status == 200:
        print("✅ POST + query params 成功")
        print(json.dumps(data, ensure_ascii=False, indent=2)[:3000])


# ---------- 3. 战队排名：摸清 data 的结构 ----------
log_section("3. 战队排名：https://esports-data.5eplaycdn.com/v1/api/csgo/new/rank/team_list")

RANK_URL = "https://esports-data.5eplaycdn.com/v1/api/csgo/new/rank/team_list"

status, data = try_request("POST", RANK_URL, json={})
if status == 200 and isinstance(data, dict):
    print(f"顶层 keys: {list(data.keys())}")
    inner = data.get("data")
    print(f"data 类型: {type(inner).__name__}")

    if isinstance(inner, dict):
        print(f"data 内部 keys: {list(inner.keys())}")
        # 自动寻找第一个 list 类型的字段
        for key, value in inner.items():
            if isinstance(value, list):
                print(f"  ✅ 发现列表字段: data['{key}']，长度 = {len(value)}")
                if value:
                    print(f"  第一条: {json.dumps(value[0], ensure_ascii=False, indent=2)[:1500]}")
                break
        else:
            print("  ⚠️ data 内部没有 list 字段，完整结构如下：")
            print(json.dumps(inner, ensure_ascii=False, indent=2)[:2000])

    elif isinstance(inner, list):
        print(f"✅ data 本身就是列表，长度 = {len(inner)}")
        if inner:
            print(f"第一条: {json.dumps(inner[0], ensure_ascii=False, indent=2)[:1500]}")
