# 测试与调试脚本

所有测试、调试脚本统一放在 `tests/` 下，按用途分类。`tests/fixtures/` 存放离线 HTML，供解析层测试复用。

```
tests/
├── fixtures/liquipedia/         # 离线 HTML 快照（Donk、Team_Spirit、TYLOO、ZywOo、Valve_Regional_Standings）
├── unit/                        # 单元测试（unittest，全部离线）
│   ├── test_models.py               # 模型层：构造 / 序列化往返
│   ├── test_player_parser.py        # 选手页解析器（双国籍、原名 + 罗马音）
│   ├── test_team_parser.py          # 战队页解析器
│   ├── test_services.py             # service 层：缓存 / 降级 / TTL（网络 mock）
│   ├── test_resolver.py             # 单个页面名挑选规则（/战队 路径）
│   ├── test_ambiguity.py            # 重名消歧：候选解析、会话、page_name 直查
│   ├── test_tools.py                # 回复文本格式化（真名 / 籍贯 / 新鲜度 / 消歧面板）
│   ├── test_bot_client.py           # 指令层：Markdown 面板、按钮、数字回复
│   ├── test_api_client.py           # Liquipedia 重定向跟随与返回形状
│   ├── test_memory_cache.py         # 内存缓存：TTL / 清空 / 过期清理
│   ├── test_rankings_parser.py      # Valve_Regional_Standings 解析
│   ├── test_schedule_layers.py      # 赛程：模型 → 解析 → 请求 三层
│   ├── test_schedule_service.py     # 赛程 service：缓存 / 降级
│   ├── test_format_schedule.py      # 赛程回复格式化（时区 / 状态 / 排序）
│   └── test_living_strvice.py       # 直播状态 service
├── integration/                 # 联调测试：请求层 → 解析层 → 模型层
│   └── test_integration.py          # 默认读 fixture；--live 走真实请求
├── manual/                      # 手工测试（人工观察输出，不做断言）
│   └── cli_test.py                  # 模拟“用户输入 → service → 格式化回复”
└── debug/                       # 调试与探查脚本（会发真实网络请求）
    ├── debug_search_titles.py       # Liquipedia 搜索返回哪些页面标题
    ├── inspect_liquipedia.py        # 探查选手/战队页面结构，并保存 fixture
    ├── inspect_valve_rankings.py    # 探查 Valve_Regional_Standings 页面结构
    ├── diagnose_5eplay.py           # 探查 5EPlay 接口结构
    ├── diagnose_rankings_parser.py  # 排名解析器排障
    ├── check_living_e2e.py          # /living 端到端冒烟
    ├── check_streamer_direct.py     # 单平台开播探测
    ├── diagnose_living.py           # 直播状态探测排障
    ├── douyu_find_fileds.py         # 找斗鱼页面里的状态字段
    └── douyu_room_diff.py           # 对比不同斗鱼房间的状态字段
```

## 常用命令（均在项目根目录执行）

```bash
# 全部单元测试（当前 210 个，2 个按环境跳过）
python -m unittest discover -s tests -t . -v

# 单个测试模块
python -m unittest tests.unit.test_models -v
python -m unittest tests.unit.test_services -v
python -m unittest tests.unit.test_ambiguity -v

# 联调测试（离线 fixture / 真实请求）
python tests/integration/test_integration.py
python tests/integration/test_integration.py --live

# 手工命令行测试
python tests/manual/cli_test.py
python tests/manual/cli_test.py /战队 spirit

# 调试脚本
python tests/debug/debug_search_titles.py
python tests/debug/inspect_liquipedia.py Donk Team_Spirit
python tests/debug/diagnose_5eplay.py
```

## 约定

- `unit/` 里的模块必须以 `test_` 开头，才能被 `unittest discover` 收集。
- `manual/`、`debug/` 的脚本不以 `test_` 开头，避免误跑（它们依赖网络或交互输入）。
- 抓取新的 fixture 用 `tests/debug/inspect_liquipedia.py`，HTML 会写入 `tests/fixtures/liquipedia/`，注意遵守 Liquipedia 的 1 次/30 秒限速。
- 测试全部离线：网络调用一律 mock；需要 fixture 的用例在缺失时 `skip`。
