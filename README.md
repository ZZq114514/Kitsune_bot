# 酒狐 Bot（Kitsune Bot）

面向中文 CS2 社群的 QQ 官方机器人，提供选手查询、战队查询、Valve 排名、当日赛程和主播开播状态。

- **技术栈**：Python 3.12+（开发环境 3.15）、[botpy](https://github.com/tencent-connect/botpy)（QQ 官方机器人 SDK）、httpx（异步 HTTP）、BeautifulSoup + lxml、dataclass
- **数据来源**：Liquipedia、Valve Regional Standings、BO3.gg（经 Crawlora 聚合）、B 站 / 斗鱼 / 虎牙直播状态
- **缓存**：文件缓存（`data/cache/`，跨重启）+ 内存缓存（进程内短期）

---

## 指令一览

| 指令 | 说明 | 数据源 | 示例 |
|---|---|---|---|
| `/选手 <ID 或名字>` | 查选手；重名时弹出 Markdown 选项面板（按钮点选，也可回数字） | Liquipedia | `/选手 zero` |
| `/战队 <名字>` | 查战队；支持别名表（天禄 / 小蜜蜂 / navi 等） | Liquipedia | `/战队 spirit` |
| `/排名 <赛区>` | Valve 区域排名（VRS）；赛区：`世界` / `欧洲` / `美洲` / `亚洲` | Liquipedia | `/排名 欧洲` |
| `/赛程` | 当日（UTC）S 级赛事，时间按北京时间显示 | Crawlora（BO3.gg） | `/赛程` |
| `/living` | 合作 CS2 主播是否在播（B 站 / 斗鱼 / 虎牙） | 各直播平台 | `/living` |

指令需在群聊/频道中 `@机器人` 触发（`bot.py` 监听 `on_at_message_create` 与 `on_group_at_message_create`）。

**消歧交互示例**：

```
/选手 zero
→ （Markdown 消息，带按钮）
   ## 查到多个叫 zero 的选手

   点击下方按钮直接选择；也可以回复数字（120 秒内有效）：

   1. Zero（斯洛伐克，退役）
   2. Zero (Li Junqi)（中国，现役）
   3. Zero (Su Jingshen)（TYLOO，中国，现役）

   [1] [2] [3]        ← 内联键盘按钮

点击 [2]（群聊里会填入输入框并自动 @机器人，单聊直接发送）
→ /选手 #Zero (Li Junqi)
→ 👤 Zero (Li Junqi)
   真名：李俊麒（Li Junqi）
   籍贯：中国
   ...
```

按钮是 QQ 的「指令按钮」：`data` 里直接带着目标页面名（`/选手 #<页面名>`），所以**不依赖 120 秒的消歧会话**，晚点再点也能查到；输入框里会自动带上 `@机器人`。也仍支持原来的「回复数字」方式（走内存会话，120 秒内有效）。频道没有 Markdown 内邀权限时会自动退回纯文本编号列表。

---

## 快速开始

### 1. 环境

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows；Linux/macOS 用 source .venv/bin/activate
pip install -r requirements.txt
```

### 2. 配置

仓库里只有示例配置，真实配置被 `.gitignore` 忽略：

```bash
# QQ 机器人凭据
copy config.example.yaml config.yaml          # 填 appid / secret
# Crawlora API Key（/赛程 需要）
copy api_client/api_config_example.yaml api_client/api_config.yaml   # 填 crawlora_api_key
```

`config.yaml` 来自 QQ 开放平台机器人后台；`api_config.yaml` 来自 Crawlora 控制台。

### 3. 运行

```bash
python bot.py
```

启动后日志写到 `botpy.log`（按天滚动，已被 git 忽略）。

---

## 目录结构

```
Kitsune_bot/
├── bot.py                      # 入口：创建 botpy.Client，注册消息处理器
├── config.example.yaml         # QQ 凭据示例（appid / secret）
├── requirements.txt
├── LICENSE                     # Apache-2.0
│
├── plugins/                    # QQ 侧：指令与回复文本
│   ├── bot_client.py           #   @Commands 处理器 + 消歧第二阶段
│   └── tools.py                #   模型 → 回复文本（选手/战队/排名/赛程/直播/新鲜度）
│
├── services/                   # 业务编排 + 缓存
│   ├── player_service.py       #   get_player：候选消歧 + 玩家缓存
│   ├── team_service.py         #   get_team
│   ├── ranking_service.py      #   get_rankings_board：VRS 榜单
│   ├── schedule_service.py     #   get_schedule：当日赛程
│   ├── living_service.py       #   get_living_status：主播开播
│   ├── ambiguity_session.py    #   待消歧会话（内存，120 秒）
│   ├── result.py               #   ServiceResult / AmbiguousResult
│   └── config.py               #   实体缓存 TTL
│
├── resolvers/
│   └── liquipedia_resolver.py  # 用户输入 → 页面名：别名、缓存、搜索打分、同名候选
│
├── parsers/                    # HTML / JSON → 模型
│   ├── player_parser.py        #   选手页（含双国籍、原名 + 罗马音）
│   ├── team_parser.py          #   战队页
│   ├── roster_parser.py        #   阵容表格
│   ├── ranking_parser.py       #   Valve_Regional_Standings 页面
│   ├── match_parser.py         #   Crawlora 比赛数组
│   └── _utils.py               #   日期 / 角色归一化
│
├── api_client/                 # HTTP 层
│   ├── _http.py                #   单例 httpx.AsyncClient
│   ├── liquipedia.py           #   fetch_page / search_page / prefix_search
│   ├── crawlora.py             #   fetch_matches（/赛程）
│   ├── stream_status.py        #   直播平台状态探测
│   ├── api_config.yaml         #   Crawlora Key（gitignored）
│   └── api_config_example.yaml
│
├── cache/
│   ├── file_cache.py           #   data/cache/<md5(key)>.json
│   └── memory_cache.py         #   进程内 dict（赛程 / 直播）
│
├── models/                     # dataclass 模型
│   ├── player.py               #   Player
│   ├── team.py                 #   Team / Person / RosterMember
│   ├── ranking.py              #   Ranking
│   ├── ranking_board.py        #   RankingBoard
│   └── match.py                #   Match / MatchTeam
│
├── maps/                       # 静态映射
│   ├── maps.py                 #   国家 / 赛区 / 状态 / 角色 中英映射
│   ├── aliases.py              #   战队 / 选手别名
│   ├── major_slots.py          #   Major 晋级名额
│   └── streamers.py            #   主播名单
│
├── tests/                      # 测试与调试脚本（见 tests/README.md）
│   ├── unit/ integration/ manual/ debug/ fixtures/
│   └── README.md
│
├── data/cache/                 # 文件缓存落盘目录（gitignored）
├── test.py                     # 手边验证脚本（消歧冒烟）
└── botpy.log                   # 运行日志（gitignored）
```

---

## 架构与数据流

分层是单向的：`plugins → services → resolvers / parsers → api_client`，`models`、`maps`、`cache` 是各层共用的基础设施。

```
QQ 群 / 频道
     │  @机器人 + 文本
     ▼
bot.py  KitsuneBot._dispatch(message)
     │  handlers = [ambiguity_reply_handler, team_command, player_command,
     │              ranking_command, living_commend, matchs_commend]
     │  逐个尝试，返回 True 的接管
     ▼
plugins/bot_client.py        指令解析 / 消歧会话 / 拼回复
     ▼
services/                    业务编排 + 缓存判定
   ├── player_service   ──► resolvers.liquipedia_resolver（候选 / 页面名）
   ├── team_service     ──► resolvers.liquipedia_resolver.resolve_page
   ├── ranking_service  ──► Liquipedia Valve_Regional_Standings
   ├── schedule_service ──► Crawlora
   └── living_service   ──► 各直播平台
     ▼
parsers/  HTML、JSON → dataclass
     ▼
api_client/  单例 AsyncClient + 重试
     ▼
Liquipedia / Crawlora / B 站 / 斗鱼 / 虎牙
```

### `/选手` 主链路

```
/选手 zero
  │
  ▼
get_player("zero")                                   services/player_service.py
  │
  ├─ resolve_page_candidates("zero", "player")       resolvers/liquipedia_resolver.py
  │     ├─ ① 别名表命中 → 单候选
  │     ├─ ② candidates:v2:player:zero 缓存（7 天）命中 → 直接用
  │     ├─ ③ search_page（全文）+ prefix_search（标题前缀）→ 合并去重
  │     │      去掉子页面（含 "/"）和非主命名空间
  │     ├─ ④ _score_title 打分：完全匹配 +100 / 前缀 +50 / 短标题 +15 …
  │     │      保留：分差 ≤20 或「主名字相同」（重名选手必留），截前 5 个
  │     └─ ⑤ 单候选直接返回；多候选逐个 _build_display（先查缓存，未命中才抓页面）
  │
  ├─ 0 个候选 → None → 「未找到该选手」
  ├─ 1 个    → 直接查详情
  └─ 多个    → AmbiguousResult → 回编号列表 + 内存会话（120 秒）
```

选中编号后走 `get_player(query, page_name=...)`，跳过解析，直接：

```
player:{页面名} 缓存（schema 版本校验）──命中──► ServiceResult(from_cache=True)
        │
        └─ fetch_page(page)  action=parse&redirects=1
              ├─ 失败 → 过期缓存（stale=True）→ 没有则 None
              └─ parse_player_page(html, canonical)  lxml → Player → 写缓存
```

重定向页（如 `Danking` → `DANK1NG`）会跟随 `redirects=1` 展开，并用 API 返回的 `parse.title` 作为 `Player.id`。

### 团队与其它指令

- `/战队`：`resolve_page`（别名 → 解析缓存 → 全文搜索 → `_pick_best`）→ `team:{页面名}` 缓存 → `fetch_page_html` → `parse_team_page`。
- `/排名`：`rankings:{region}` 缓存（24 小时）→ 抓 `Valve_Regional_Standings` → `parse_rankings_page` 返回 Global + 三个赛区 → 命中赛区返回；名额来自 `maps/major_slots.py`。
- `/赛程`：`schedule:{tier}:{date}` 内存缓存（30 分钟）→ `fetch_matches`（Crawlora）→ `parse_matches`。
- `/living`：`living:status` 内存缓存（3 分钟）→ 并发探测 `maps/streamers.py` 里的主播。

---

## 缓存与新鲜度

| 内容 | 存储 | 缓存键 | TTL |
|---|---|---|---|
| 选手实体 | 文件 | `player:{页面名}` | 24 小时 |
| 战队实体 | 文件 | `team:{页面名}` | 24 小时 |
| 选手候选列表 | 文件 | `candidates:v2:player:{query}` | 7 天 |
| 战队单选解析 | 文件 | `resolve:team:{query}` | 7 天 |
| Valve 排名 | 文件 | `rankings:{region}` | 24 小时 |
| 当日赛程 | 内存 | `schedule:{tier}:{date}` | 30 分钟 |
| 直播状态 | 内存 | `living:status` | 3 分钟 |
| 待消歧会话 | 内存 | `(channel, user)` | 120 秒 |

**文件缓存**：`data/cache/<md5(缓存键)>.json`，内容 `{"fetched_at": 时间戳, "value": ...}`，TTL 在**读取时**判断。
`Player` 载荷带 `schema` 版本（当前 3），版本不符或缺少 `countries` 时按未命中处理，避免旧解析口径的数据继续被读到。

**降级**：请求失败时读过期缓存（`stale=True`），回复里加 `⚠️ 当前为缓存数据（X 前），可能不是最新`。

**新鲜度提示**：选手/战队在缓存命中时回复末尾带 `🕒 数据更新于 X 前`（或 `🕒 数据刚刚更新`）；新拉的数据不加提示。

**为什么是 24 小时**：真名/生日/国籍几乎不变，但**所属队伍、状态**在转会期会变，7 天太旧；24 小时在流动性正确性和 Liquipedia 请求量之间取平衡（常量在 `services/config.py`，`resolvers/liquipedia_resolver.py` 的 `PLAYER_CACHE_TTL` 需同步改）。

---

## HTTP 与限速

- `api_client/_http.py` 维护进程内**单例** `httpx.AsyncClient`：
  - timeout：connect 5s / read 20s / write 10s / pool 5s
  - 连接池：`max_connections=20`、`max_keepalive_connections=10`
  - `_get_with_retry` 只对 `ConnectTimeout` 重试（共 3 次、间隔 2 秒）
- **Liquipedia 的 `action=parse` 限 1 次/30 秒**：这是最需要留意的限速。
  - 选手/战队实体缓存 24 小时，唯一候选不补描述（省一次 parse）
  - 多候选时逐个补描述，每个都先查 `player:{页面名}` 缓存，命中的不发请求
  - 候选描述失败时退回页面名，不阻塞消歧
- `close_client()` 已提供，但 `bot.py` 退出时尚未调用（进程结束会有一条未关闭连接告警，无功能影响）。

---

## 数据源

| 数据 | 接口 / 页面 | 模块 |
|---|---|---|
| 选手、战队页面 HTML | `action=parse&prop=text&redirects=1`，`https://liquipedia.net/counterstrike/api.php` | `api_client/liquipedia.py` |
| 页面搜索 / 同名候选 | `list=search`（全文）、`list=prefixsearch`（标题前缀） | 同上 |
| Valve 排名 | Liquipedia 页面 `Valve_Regional_Standings` | `parsers/ranking_parser.py` |
| 当日赛程 | Crawlora `/bo3/match-history`（game=cs2, tier=s, 20 条） | `api_client/crawlora.py` |
| 直播状态 | B 站 `Room/get_info`；斗鱼 / 虎牙页面内嵌 JSON 正则提取 | `api_client/stream_status.py` |

`tests/debug/` 里还有 5EPlay 接口探查脚本（仅调试用，未接入正式流程）。

---

## 配置与扩展

| 想改什么 | 改哪里 |
|---|---|
| QQ 机器人凭据 | `config.yaml`（`appid`、`secret`） |
| Crawlora Key | `api_client/api_config.yaml`（`crawlora_api_key`） |
| 主播名单 | `maps/streamers.py`（`Streamer(名称, 平台, 房间号)`） |
| 战队/选手别名 | `maps/aliases.py` |
| 国家 / 赛区 / 状态 / 角色 中文名 | `maps/maps.py` |
| Major 晋级名额 | `maps/major_slots.py` |
| 实体缓存时长 | `services/config.py` 的 `TTL_PLAYER` / `TTL_TEAM`，以及 `resolvers/liquipedia_resolver.py` 的 `PLAYER_CACHE_TTL` |
| 候选数量 / 同名保留窗口 | `resolvers/liquipedia_resolver.py` 的 `MAX_CANDIDATES` / `SCORE_WINDOW` |

**新增一条指令**的大致步骤：

1. 需要新接口就加 `api_client/xxx.py`（复用 `get_client()`，失败返回 `None`）
2. 新数据在 `models/` 加 dataclass（带 `to_dict` / `from_dict`，便于缓存）
3. 在 `services/` 加聚合函数，缓存与降级逻辑参考 `player_service`
4. 在 `plugins/tools.py` 加格式化函数
5. 在 `plugins/bot_client.py` 用 `@Commands("/指令")` 写处理器
6. 加入 `bot.py` 的 `handlers` 列表
7. 在 `tests/unit/` 补测试

---

## 测试

```bash
# 全量单元测试（210 个，全部离线；2 个按环境跳过）
python -m unittest discover -s tests -t . -v

# 单个模块
python -m unittest tests.unit.test_services -v
python -m unittest tests.unit.test_ambiguity -v

# 联调测试（默认读 fixture；--live 走真实请求，注意 Liquipedia 限速）
python tests/integration/test_integration.py
python tests/integration/test_integration.py --live

# 手工命令行测试（不需要 QQ / botpy 连接）
python tests/manual/cli_test.py
python tests/manual/cli_test.py /战队 spirit
```

测试与调试脚本的分类说明见 [`tests/README.md`](tests/README.md)。

---

## 已知限制

- **parse 失败没有过期缓存兜底**：`fetch` 失败会回落到过期缓存；但 HTML 拿到了却解析不出来（无 Infobox 的消歧页等）会直接返回「未找到」。
- **`/赛程` 的“今日”按 UTC 日期**：`datetime.now(timezone.utc)` 取当天，再用北京时间显示具体时间，跨天标「次日」；北京时间 0–8 点之间与“北京今天”可能差一天。
- **排名只解析 Liquipedia 当前页面结构**：页面改版需要同步改 `parsers/ranking_parser.py`；Major 名额是 `maps/major_slots.py` 的手工预测值。
- **多候选消歧要逐个 parse**：受 Liquipedia 1 次/30 秒限制，第 2 个起可能拿不到描述，此时列表只显示页面名（仍有缓存写穿兜底）。
- **`/living` 主播名单是硬编码**：新增/下播的博主需手改 `maps/streamers.py`。
- **`close_client()` 未在退出时调用**。
- **消歧按钮在群聊需要用户再点一次发送**：QQ 的指令按钮点击后会把 `@机器人 /选手 #<页面名>` 填入输入框，`enter=true`（点击即发送）只在单聊生效；频道场景的自定义 Markdown 需要内邀权限，没有权限时已自动退回纯文本编号列表。
- **`test.py` 是根目录的手边验证脚本**，不属于测试套件，可随时删。

---

## License

Apache License 2.0，见 [LICENSE](LICENSE)。
