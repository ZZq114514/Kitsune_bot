'''
The role of this model is to mapping the English game-term to Chinese game-term
'''
# 队内位置映射
ROLE_EN_TO_ZH = {
    # 狙击手
    "awper": "狙击手",
    "awp": "狙击手",
    "sniper": "狙击手",

    # 指挥
    "igl": "指挥",
    "in-game leader": "指挥",
    "in game leader": "指挥",
    "in-game-leader": "指挥",

    # 自由人
    "lurker": "自由人",
    "lurk": "自由人",

    # 突破手
    "entry": "突破手",
    "entryfragger": "突破手",
    "entry fragger": "突破手",
    "entry-fragger": "突破手",

    # 辅助
    "support": "辅助",
    "supporter": "辅助",
    "support player": "辅助",
    "caster": "道具手",

    # 步枪手
    "rifler": "步枪手",
    "rifle": "步枪手",
    "rifleman": "步枪手",

    # 非选手职位
    "coach": "教练",
    "analyst": "分析师",
    "broadcast analyst": "转播分析师",
}

# 服役状态映射
SERVING_STATE = {
    "active": "现役",
    "retired": "退役",
    "inactive": "不活跃",
    "free agent": "自由职业者",
}

# 国家映射
COUNTRY_OR_DISTRICT_MAP = {
    "France": "法国",
    "Ukraine": "乌克兰",
    "Russia": "俄罗斯",
    "Denmark": "丹麦",
    "Sweden": "瑞典",
    "Brazil": "巴西",
    "United States": "美国",
    "Poland": "波兰",
    "Finland": "芬兰",
    "Lithuania": "立陶宛",
    "Croatia": "克罗地亚",
    "Kazakhstan": "哈萨克斯坦",
    "China": "中国",
    "Germany": "德国",
    "Belgium": "比利时",
    "Canada": "加拿大",
    "United Kingdom": "英国",
    "Australia": "澳大利亚",
    "Mongolia": "蒙古",
    "South Korea": "韩国",
    "Estonia": "爱沙尼亚",
    "Bosnia and Herzegovina": "波黑",
    "Hongkong": "中国香港",
    "Macao": "中国澳门",
    "Macau": "中国澳门",
    "Hong Kong": "中国香港",
    "Taiwan Province of China": "中国台湾",
    "Taiwan, China": "中国台湾",
    "Chinese Taiwan": "中国台湾",
    "Taiwan": "中国台湾",
    # 欧洲
    "Spain": "西班牙",
    "Portugal": "葡萄牙",
    "Italy": "意大利",
    "Netherlands": "荷兰",
    "Norway": "挪威",
    "Austria": "奥地利",
    "Switzerland": "瑞士",
    "Ireland": "爱尔兰",
    "Czech Republic": "捷克",
    "Slovakia": "斯洛伐克",
    "Slovenia": "斯洛文尼亚",
    "Serbia": "塞尔维亚",
    "Kosovo": "科索沃",
    "Montenegro": "黑山",
    "North Macedonia": "北马其顿",
    "Hungary": "匈牙利",
    "Romania": "罗马尼亚",
    "Bulgaria": "保加利亚",
    "Greece": "希腊",
    "Latvia": "拉脱维亚",
    "Belarus": "白俄罗斯",
    "Georgia": "格鲁吉亚",
    "Azerbaijan": "阿塞拜疆",
    # 中东 / 中亚
    "Turkey": "土耳其",
    "Israel": "以色列",
    "Iraq": "伊拉克",
    "Iran": "伊朗",
    "Jordan": "约旦",
    "Lebanon": "黎巴嫩",
    "Syria": "叙利亚",
    "United Arab Emirates": "阿联酋",
    "Uzbekistan": "乌兹别克斯坦",
    # 亚洲
    "India": "印度",
    "Indonesia": "印度尼西亚",
    "Malaysia": "马来西亚",
    "Singapore": "新加坡",
    "Thailand": "泰国",
    "Vietnam": "越南",
    "Philippines": "菲律宾",
    "Japan": "日本",
    # 其它
    "New Zealand": "新西兰",
    "Argentina": "阿根廷",
    "Uruguay": "乌拉圭",
    "Chile": "智利",
    "Mexico": "墨西哥",
    "South Africa": "南非",
    "Egypt": "埃及",
    "Algeria": "阿尔及利亚",
    "Tunisia": "突尼斯",
    "Morocco": "摩洛哥",
}

REGION_MAP = {
    "Europe": "欧洲",
    "Asia": "亚洲",
    "Africa": "非洲",
    "Oceania": "澳洲",
    "South America": "南美",
    "North America": "北美",
    "CIS": "独联体",
}

REVERSE_REGION_MAP = {
    "亚洲": "asia",
    "美洲": "americas",
    "欧洲": "europe",
    "世界": "global",
}