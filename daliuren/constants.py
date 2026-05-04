"""
大六壬 constants — all static lookup tables and enumerations.
No computation logic. Every other module imports from here.
"""

from enum import IntEnum

# =============================================================================
# Heavenly Stems (天干)
# =============================================================================

class Stem(IntEnum):
    """十天干，索引 1-10."""
    JIA = 1   # 甲
    YI = 2    # 乙
    BING = 3  # 丙
    DING = 4  # 丁
    WU = 5    # 戊
    JI = 6    # 己
    GENG = 7  # 庚
    XIN = 8   # 辛
    REN = 9   # 壬
    GUI = 10  # 癸

STEM_NAMES: dict[Stem, str] = {
    Stem.JIA: "甲", Stem.YI: "乙", Stem.BING: "丙", Stem.DING: "丁",
    Stem.WU: "戊", Stem.JI: "己", Stem.GENG: "庚", Stem.XIN: "辛",
    Stem.REN: "壬", Stem.GUI: "癸",
}

STEM_WUXING: dict[Stem, str] = {  # 五行
    Stem.JIA: "木", Stem.YI: "木",
    Stem.BING: "火", Stem.DING: "火",
    Stem.WU: "土", Stem.JI: "土",
    Stem.GENG: "金", Stem.XIN: "金",
    Stem.REN: "水", Stem.GUI: "水",
}

STEM_YIN_YANG: dict[Stem, bool] = {  # True=阳, False=阴
    Stem.JIA: True, Stem.YI: False, Stem.BING: True, Stem.DING: False,
    Stem.WU: True, Stem.JI: False, Stem.GENG: True, Stem.XIN: False,
    Stem.REN: True, Stem.GUI: False,
}

STEM_COMBINE: dict[Stem, Stem] = {  # 天干五合
    Stem.JIA: Stem.JI, Stem.JI: Stem.JIA,
    Stem.YI: Stem.GENG, Stem.GENG: Stem.YI,
    Stem.BING: Stem.XIN, Stem.XIN: Stem.BING,
    Stem.DING: Stem.REN, Stem.REN: Stem.DING,
    Stem.WU: Stem.GUI, Stem.GUI: Stem.WU,
}

# =============================================================================
# Earthly Branches (地支)
# =============================================================================

class Branch(IntEnum):
    """十二地支，索引 1-12."""
    ZI = 1    # 子
    CHOU = 2  # 丑
    YIN = 3   # 寅
    MAO = 4   # 卯
    CHEN = 5  # 辰
    SI = 6    # 巳
    WU = 7    # 午
    WEI = 8   # 未
    SHEN = 9  # 申
    YOU = 10  # 酉
    XU = 11   # 戌
    HAI = 12  # 亥

BRANCH_NAMES: dict[Branch, str] = {
    Branch.ZI: "子", Branch.CHOU: "丑", Branch.YIN: "寅", Branch.MAO: "卯",
    Branch.CHEN: "辰", Branch.SI: "巳", Branch.WU: "午", Branch.WEI: "未",
    Branch.SHEN: "申", Branch.YOU: "酉", Branch.XU: "戌", Branch.HAI: "亥",
}

BRANCH_WUXING: dict[Branch, str] = {
    Branch.ZI: "水", Branch.CHOU: "土",
    Branch.YIN: "木", Branch.MAO: "木",
    Branch.CHEN: "土", Branch.SI: "火",
    Branch.WU: "火", Branch.WEI: "土",
    Branch.SHEN: "金", Branch.YOU: "金",
    Branch.XU: "土", Branch.HAI: "水",
}

BRANCH_YIN_YANG: dict[Branch, bool] = {  # True=阳, False=阴
    Branch.ZI: True, Branch.CHOU: False, Branch.YIN: True, Branch.MAO: False,
    Branch.CHEN: True, Branch.SI: False, Branch.WU: True, Branch.WEI: False,
    Branch.SHEN: True, Branch.YOU: False, Branch.XU: True, Branch.HAI: False,
}

BRANCH_ORDER: list[Branch] = [
    Branch.ZI, Branch.CHOU, Branch.YIN, Branch.MAO,
    Branch.CHEN, Branch.SI, Branch.WU, Branch.WEI,
    Branch.SHEN, Branch.YOU, Branch.XU, Branch.HAI,
]

# =============================================================================
# Five Elements (五行) generation and conquest cycles
# =============================================================================

WUXING_SHENG: dict[str, str] = {  # 五行相生: key 生 value
    "木": "火", "火": "土", "土": "金", "金": "水", "水": "木",
}

WUXING_KE: dict[str, str] = {  # 五行相克: key 克 value
    "木": "土", "土": "水", "水": "火", "火": "金", "金": "木",
}

def wuxing_sheng(element: str) -> str:
    """Return the element that `element` produces (生)."""
    return WUXING_SHENG[element]

def wuxing_ke(element: str) -> str:
    """Return the element that `element` conquers (克)."""
    return WUXING_KE[element]


# =============================================================================
# Ten Stems Lodging Palace (十干寄宫) — where each stem resides on earth plate
# =============================================================================

STEM_LODGE: dict[Stem, Branch] = {
    Stem.JIA: Branch.YIN,    # 甲寄寅
    Stem.YI: Branch.CHEN,    # 乙寄辰
    Stem.BING: Branch.SI,    # 丙寄巳
    Stem.DING: Branch.WEI,   # 丁寄未
    Stem.WU: Branch.SI,      # 戊寄巳
    Stem.JI: Branch.WEI,     # 己寄未
    Stem.GENG: Branch.SHEN,  # 庚寄申
    Stem.XIN: Branch.XU,     # 辛寄戌
    Stem.REN: Branch.HAI,    # 壬寄亥
    Stem.GUI: Branch.CHOU,   # 癸寄丑
}

# =============================================================================
# 地支相互关系: 六合、三合、六冲、相刑、六害、六破
# =============================================================================

LIU_HE: dict[Branch, Branch] = {  # 六合
    Branch.ZI: Branch.CHOU, Branch.CHOU: Branch.ZI,
    Branch.YIN: Branch.HAI, Branch.HAI: Branch.YIN,
    Branch.MAO: Branch.XU, Branch.XU: Branch.MAO,
    Branch.CHEN: Branch.YOU, Branch.YOU: Branch.CHEN,
    Branch.SI: Branch.SHEN, Branch.SHEN: Branch.SI,
    Branch.WU: Branch.WEI, Branch.WEI: Branch.WU,
}

CHONG: dict[Branch, Branch] = {  # 六冲 (opposite branch)
    Branch.ZI: Branch.WU, Branch.WU: Branch.ZI,
    Branch.CHOU: Branch.WEI, Branch.WEI: Branch.CHOU,
    Branch.YIN: Branch.SHEN, Branch.SHEN: Branch.YIN,
    Branch.MAO: Branch.YOU, Branch.YOU: Branch.MAO,
    Branch.CHEN: Branch.XU, Branch.XU: Branch.CHEN,
    Branch.SI: Branch.HAI, Branch.HAI: Branch.SI,
}

# 三合局 group -> element
SAN_HE_GROUPS: list[tuple[Branch, ...]] = [
    (Branch.SHEN, Branch.ZI, Branch.CHEN),   # 水局
    (Branch.HAI, Branch.MAO, Branch.WEI),    # 木局
    (Branch.YIN, Branch.WU, Branch.XU),      # 火局
    (Branch.SI, Branch.YOU, Branch.CHOU),    # 金局
]

SAN_HE_WUXING: dict[tuple[Branch, ...], str] = {
    (Branch.SHEN, Branch.ZI, Branch.CHEN): "水",
    (Branch.HAI, Branch.MAO, Branch.WEI): "木",
    (Branch.YIN, Branch.WU, Branch.XU): "火",
    (Branch.SI, Branch.YOU, Branch.CHOU): "金",
}

def get_san_he_group(branch: Branch) -> tuple[Branch, ...]:
    """Return the 三合 group containing this branch."""
    for g in SAN_HE_GROUPS:
        if branch in g:
            return g
    raise ValueError(f"Invalid branch: {branch}")

# 三合局长生位 (孟位/四生位) — used in 别责 (阴日)
SAN_HE_MENG: dict[Branch, Branch] = {
    # 寅午戌 -> 寅
    Branch.YIN: Branch.YIN, Branch.WU: Branch.YIN, Branch.XU: Branch.YIN,
    # 亥卯未 -> 亥
    Branch.HAI: Branch.HAI, Branch.MAO: Branch.HAI, Branch.WEI: Branch.HAI,
    # 申子辰 -> 申
    Branch.SHEN: Branch.SHEN, Branch.ZI: Branch.SHEN, Branch.CHEN: Branch.SHEN,
    # 巳酉丑 -> 巳
    Branch.SI: Branch.SI, Branch.YOU: Branch.SI, Branch.CHOU: Branch.SI,
}

# 三合局帝旺位 (仲位) — used in 驿马
SAN_HE_ZHONG: dict[Branch, Branch] = {
    Branch.YIN: Branch.WU, Branch.WU: Branch.WU, Branch.XU: Branch.WU,   # 午
    Branch.HAI: Branch.MAO, Branch.MAO: Branch.MAO, Branch.WEI: Branch.MAO,  # 卯
    Branch.SHEN: Branch.ZI, Branch.ZI: Branch.ZI, Branch.CHEN: Branch.ZI,   # 子
    Branch.SI: Branch.YOU, Branch.YOU: Branch.YOU, Branch.CHOU: Branch.YOU,  # 酉
}

# 相刑 (punishment)
XING: dict[Branch, Branch] = {
    Branch.YIN: Branch.SI,   # 寅刑巳
    Branch.SI: Branch.SHEN,  # 巳刑申
    Branch.SHEN: Branch.YIN, # 申刑寅 (无恩之刑)
    Branch.CHOU: Branch.XU,  # 丑刑戌
    Branch.XU: Branch.WEI,   # 戌刑未
    Branch.WEI: Branch.CHOU, # 未刑丑 (恃势之刑)
    Branch.ZI: Branch.MAO,   # 子刑卯
    Branch.MAO: Branch.ZI,   # 卯刑子 (无礼之刑)
}

# 自刑 (self-punishment)
SELF_XING: set[Branch] = {Branch.CHEN, Branch.WU, Branch.YOU, Branch.HAI}

# 六害 (harm)
HAI: dict[Branch, Branch] = {
    Branch.ZI: Branch.WEI, Branch.WEI: Branch.ZI,
    Branch.CHOU: Branch.WU, Branch.WU: Branch.CHOU,
    Branch.YIN: Branch.SI, Branch.SI: Branch.YIN,
    Branch.MAO: Branch.CHEN, Branch.CHEN: Branch.MAO,
    Branch.SHEN: Branch.HAI, Branch.HAI: Branch.SHEN,
    Branch.YOU: Branch.XU, Branch.XU: Branch.YOU,
}

# 六破 (break)
PO: dict[Branch, Branch] = {
    Branch.ZI: Branch.YOU, Branch.YOU: Branch.ZI,
    Branch.YIN: Branch.HAI, Branch.HAI: Branch.YIN,
    Branch.CHEN: Branch.CHOU, Branch.CHOU: Branch.CHEN,
    Branch.WU: Branch.MAO, Branch.MAO: Branch.WU,
    Branch.SHEN: Branch.SI, Branch.SI: Branch.SHEN,
    Branch.XU: Branch.WEI, Branch.WEI: Branch.XU,
}

# 长生/沐浴/冠带/临官/帝旺/衰/病/死/墓/绝/胎/养 — 十干长生位
CHANG_SHENG: dict[Stem, Branch] = {
    Stem.JIA: Branch.HAI, Stem.YI: Branch.WU,
    Stem.BING: Branch.YIN, Stem.DING: Branch.YOU,
    Stem.WU: Branch.YIN, Stem.JI: Branch.YOU,
    Stem.GENG: Branch.SI, Stem.XIN: Branch.ZI,
    Stem.REN: Branch.SHEN, Stem.GUI: Branch.MAO,
}

# 墓库 (tomb)
MU_KU: dict[Stem, Branch] = {
    Stem.JIA: Branch.WEI, Stem.YI: Branch.XU,
    Stem.BING: Branch.XU, Stem.DING: Branch.CHOU,
    Stem.WU: Branch.XU, Stem.JI: Branch.CHOU,
    Stem.GENG: Branch.CHOU, Stem.XIN: Branch.CHEN,
    Stem.REN: Branch.CHEN, Stem.GUI: Branch.WEI,
}

# =============================================================================
# 贵人 (Nobleman) tables
# =============================================================================

# Day stem -> (昼贵 branch, 夜贵 branch)
NOBLEMAN_TABLE: dict[Stem, tuple[Branch, Branch]] = {
    Stem.JIA: (Branch.CHOU, Branch.WEI),   # 甲: 昼丑 夜未
    Stem.YI: (Branch.ZI, Branch.SHEN),     # 乙: 昼子 夜申
    Stem.BING: (Branch.HAI, Branch.YOU),   # 丙: 昼亥 夜酉
    Stem.DING: (Branch.HAI, Branch.YOU),   # 丁: 昼亥 夜酉
    Stem.WU: (Branch.CHOU, Branch.WEI),    # 戊: 昼丑 夜未
    Stem.JI: (Branch.ZI, Branch.SHEN),     # 己: 昼子 夜申
    Stem.GENG: (Branch.WU, Branch.YIN),    # 庚: 昼午 夜寅
    Stem.XIN: (Branch.WU, Branch.YIN),     # 辛: 昼午 夜寅
    Stem.REN: (Branch.MAO, Branch.SI),     # 壬: 昼卯 夜巳
    Stem.GUI: (Branch.MAO, Branch.SI),     # 癸: 昼卯 夜巳
}

# 昼时 (day hours): 卯辰巳午未申
DAY_HOURS: set[Branch] = {Branch.MAO, Branch.CHEN, Branch.SI, Branch.WU, Branch.WEI, Branch.SHEN}
# 夜时 (night hours): 酉戌亥子丑寅
NIGHT_HOURS: set[Branch] = {Branch.YOU, Branch.XU, Branch.HAI, Branch.ZI, Branch.CHOU, Branch.YIN}

# 顺治宫: 贵人落在亥子丑寅卯辰 -> 顺行
SHUN_DI: set[Branch] = {Branch.HAI, Branch.ZI, Branch.CHOU, Branch.YIN, Branch.MAO, Branch.CHEN}
# 逆治宫: 贵人落在巳午未申酉戌 -> 逆行
NI_DI: set[Branch] = {Branch.SI, Branch.WU, Branch.WEI, Branch.SHEN, Branch.YOU, Branch.XU}

# 十二天将固定顺序
GENERAL_NAMES: list[str] = [
    "贵人", "螣蛇", "朱雀", "六合", "勾陈", "青龙",
    "天空", "白虎", "太常", "玄武", "太阴", "天后",
]

# =============================================================================
# 五鼠遁 / 五虎遁
# =============================================================================

# 五鼠遁基数: 日干 -> 时干起算移位
#   甲己 -> 甲(1), 乙庚 -> 丙(3), 丙辛 -> 戊(5), 丁壬 -> 庚(7), 戊癸 -> 壬(9)
#   coded as stem index (1-based)
WU_SHU_BASE: dict[Stem, int] = {
    Stem.JIA: 1, Stem.JI: 1,
    Stem.YI: 3, Stem.GENG: 3,
    Stem.BING: 5, Stem.XIN: 5,
    Stem.DING: 7, Stem.REN: 7,
    Stem.WU: 9, Stem.GUI: 9,
}

# 五虎遁基数: 年干 -> 月干起算移位
#   甲己 -> 丙(3), 乙庚 -> 戊(5), 丙辛 -> 庚(7), 丁壬 -> 壬(9), 戊癸 -> 甲(1)
WU_HU_BASE: dict[Stem, int] = {
    Stem.JIA: 3, Stem.JI: 3,
    Stem.YI: 5, Stem.GENG: 5,
    Stem.BING: 7, Stem.XIN: 7,
    Stem.DING: 9, Stem.REN: 9,
    Stem.WU: 1, Stem.GUI: 1,
}

# =============================================================================
# 六十甲子 (Sexagenary cycle)
# =============================================================================

JIA_ZI_CYCLE: list[tuple[Stem, Branch]] = []
_ji_stems = list(Stem)
_ji_branches = list(Branch)
for _i in range(60):
    JIA_ZI_CYCLE.append((_ji_stems[_i % 10], _ji_branches[_i % 12]))

JIA_ZI_INDEX: dict[tuple[Stem, Branch], int] = {
    pair: idx for idx, pair in enumerate(JIA_ZI_CYCLE)
}

# =============================================================================
# 四孟 / 四仲 / 四季
# =============================================================================

SI_MENG: set[Branch] = {Branch.YIN, Branch.SHEN, Branch.SI, Branch.HAI}
SI_ZHONG: set[Branch] = {Branch.ZI, Branch.WU, Branch.MAO, Branch.YOU}
SI_JI: set[Branch] = {Branch.CHEN, Branch.XU, Branch.CHOU, Branch.WEI}

# =============================================================================
# 月将 (Monthly Generals) — mapped by 中气 (mid-energy)
# =============================================================================

# 中气名 -> 月将 (branch)
ZHONG_QI_TO_MONTH_GENERAL: dict[str, Branch] = {
    "冬至": Branch.CHOU,  # 丑大吉
    "大寒": Branch.ZI,    # 子神后
    "雨水": Branch.HAI,   # 亥登明
    "春分": Branch.XU,    # 戌河魁
    "谷雨": Branch.YOU,   # 酉从魁
    "小满": Branch.SHEN,  # 申传送
    "夏至": Branch.WEI,   # 未小吉
    "大暑": Branch.WU,    # 午胜光
    "处暑": Branch.SI,    # 巳太乙
    "秋分": Branch.CHEN,  # 辰天罡
    "霜降": Branch.MAO,   # 卯太冲
    "小雪": Branch.YIN,   # 寅功曹
}

MONTH_GENERAL_NAMES: dict[Branch, str] = {
    Branch.CHOU: "大吉", Branch.ZI: "神后", Branch.HAI: "登明",
    Branch.XU: "河魁", Branch.YOU: "从魁", Branch.SHEN: "传送",
    Branch.WEI: "小吉", Branch.WU: "胜光", Branch.SI: "太乙",
    Branch.CHEN: "天罡", Branch.MAO: "太冲", Branch.YIN: "功曹",
}

# =============================================================================
# 24 Solar Terms (节气)
# =============================================================================

# In order, with approximate ecliptic longitude (degrees)
SOLAR_TERMS: list[tuple[str, float, int]] = [
    # (name, ecliptic_longitude, is_jie_or_zhong: 0=节, 1=中)
    ("冬至", 270.0, 1),  # 0
    ("小寒", 285.0, 0),  # 1
    ("大寒", 300.0, 1),  # 2
    ("立春", 315.0, 0),  # 3
    ("雨水", 330.0, 1),  # 4
    ("惊蛰", 345.0, 0),  # 5
    ("春分", 0.0, 1),    # 6
    ("清明", 15.0, 0),   # 7
    ("谷雨", 30.0, 1),   # 8
    ("立夏", 45.0, 0),   # 9
    ("小满", 60.0, 1),   # 10
    ("芒种", 75.0, 0),   # 11
    ("夏至", 90.0, 1),   # 12
    ("小暑", 105.0, 0),  # 13
    ("大暑", 120.0, 1),  # 14
    ("立秋", 135.0, 0),  # 15
    ("处暑", 150.0, 1),  # 16
    ("白露", 165.0, 0),  # 17
    ("秋分", 180.0, 1),  # 18
    ("寒露", 195.0, 0),  # 19
    ("霜降", 210.0, 1),  # 20
    ("立冬", 225.0, 0),  # 21
    ("小雪", 240.0, 1),  # 22
    ("大雪", 255.0, 0),  # 23
]

# =============================================================================
# 驿马 (Post Horse) — 三合局长生位之冲
# =============================================================================

def get_yi_ma(branch: Branch) -> Branch:
    """驿马: 三合局的长生位(孟)的冲位"""
    meng = SAN_HE_MENG[branch]
    return CHONG[meng]

# =============================================================================
# Branch position categories (孟/仲/季 priority)
# =============================================================================

def branch_category(branch: Branch) -> int:
    """Return 1=孟, 2=仲, 3=季 (lower is higher priority for 涉害)."""
    if branch in SI_MENG:
        return 1
    elif branch in SI_ZHONG:
        return 2
    else:
        return 3
