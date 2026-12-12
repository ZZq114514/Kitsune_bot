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
