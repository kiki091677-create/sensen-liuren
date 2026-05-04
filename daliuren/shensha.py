"""
Shensha (神煞) — spirits and killers registry.
Each 神煞 is a callable that returns which branches it occupies.
"""

from dataclasses import dataclass
from .constants import (
    Stem, Branch, BRANCH_ORDER,
    CHONG, LIU_HE, SAN_HE_MENG,
    STEM_COMBINE, STEM_LODGE,
    STEM_YIN_YANG, BRANCH_YIN_YANG,
    SI_MENG,
    get_yi_ma, get_san_he_group,
    STEM_NAMES, BRANCH_NAMES,
)
from .models import StemBranch


@dataclass
class ShenshaContext:
    """Context passed to each 神煞 calculator."""
    year: StemBranch
    month: StemBranch
    day: StemBranch
    hour: StemBranch


def _prev_branch(b: Branch) -> Branch:
    idx = (b.value - 2) % 12
    return Branch(idx + 1)


def _next_branch(b: Branch) -> Branch:
    idx = b.value % 12
    return Branch(idx + 1)


# ─── Registry ───────────────────────────────────────────────────────────────

class ShenshaRegistry:
    def __init__(self):
        self._reg: dict[str, callable] = {}

    def register(self, name: str, calc: callable):
        self._reg[name] = calc

    def compute_all(self, ctx: ShenshaContext) -> dict[str, list[Branch]]:
        result: dict[str, list[Branch]] = {}
        for name, calc in self._reg.items():
            try:
                branches = calc(ctx)
                if branches:
                    result[name] = branches
            except Exception:
                result[name] = []
        return result


# ─── Calculator functions ───────────────────────────────────────────────────

# --- 岁煞 (Year-based) ---

def _tai_sui(ctx: ShenshaContext) -> list[Branch]:
    """太岁: year branch itself."""
    return [ctx.year.branch]

def _sui_po(ctx: ShenshaContext) -> list[Branch]:
    """岁破: opposition of 太岁."""
    return [CHONG[ctx.year.branch]]

def _bing_fu(ctx: ShenshaContext) -> list[Branch]:
    """病符: previous year's branch."""
    return [_prev_branch(ctx.year.branch)]

def _sang_men(ctx: ShenshaContext) -> list[Branch]:
    """丧门: year branch + 2."""
    idx = (ctx.year.branch.value + 1) % 12
    return [Branch(idx + 1)]

def _diao_ke(ctx: ShenshaContext) -> list[Branch]:
    """吊客: year branch - 2."""
    idx = (ctx.year.branch.value - 3) % 12
    return [Branch(idx + 1)]

def _guan_fu(ctx: ShenshaContext) -> list[Branch]:
    """官符: year branch's 三合局中的死位."""
    # Simplified: year_branch + 6
    return [CHONG[ctx.year.branch]]

def _xiao_hao(ctx: ShenshaContext) -> list[Branch]:
    """小耗: year branch - 1."""
    return [_prev_branch(ctx.year.branch)]

def _da_hao(ctx: ShenshaContext) -> list[Branch]:
    """大耗: year branch + 6 (冲)."""
    return [CHONG[ctx.year.branch]]

# --- 季煞 (Season-based) ---

def _get_season_branch(month_branch: Branch) -> tuple[str, list[Branch]]:
    """Return (season_name, [season_branches]) for a month branch."""
    if month_branch in (Branch.YIN, Branch.MAO, Branch.CHEN):
        return "春", [Branch.YIN, Branch.MAO, Branch.CHEN]
    elif month_branch in (Branch.SI, Branch.WU, Branch.WEI):
        return "夏", [Branch.SI, Branch.WU, Branch.WEI]
    elif month_branch in (Branch.SHEN, Branch.YOU, Branch.XU):
        return "秋", [Branch.SHEN, Branch.YOU, Branch.XU]
    else:
        return "冬", [Branch.HAI, Branch.ZI, Branch.CHOU]


def _tian_xi(ctx: ShenshaContext) -> list[Branch]:
    """天喜: 春戌, 夏丑, 秋辰, 冬未."""
    season, _ = _get_season_branch(ctx.month.branch)
    m = {"春": Branch.XU, "夏": Branch.CHOU, "秋": Branch.CHEN, "冬": Branch.WEI}
    return [m[season]]

def _gu_chen(ctx: ShenshaContext) -> list[Branch]:
    """孤辰: 春巳, 夏申, 秋亥, 冬寅."""
    season, _ = _get_season_branch(ctx.month.branch)
    m = {"春": Branch.SI, "夏": Branch.SHEN, "秋": Branch.HAI, "冬": Branch.YIN}
    return [m[season]]

def _gua_su(ctx: ShenshaContext) -> list[Branch]:
    """寡宿: 春丑, 夏辰, 秋未, 冬戌."""
    season, _ = _get_season_branch(ctx.month.branch)
    m = {"春": Branch.CHOU, "夏": Branch.CHEN, "秋": Branch.WEI, "冬": Branch.XU}
    return [m[season]]

def _tian_she(ctx: ShenshaContext) -> list[Branch]:
    """天赦: 春戊寅, 夏甲午, 秋戊申, 冬甲子 — simplified to branch positions."""
    season, _ = _get_season_branch(ctx.month.branch)
    m = {"春": Branch.YIN, "夏": Branch.WU, "秋": Branch.SHEN, "冬": Branch.ZI}
    return [m[season]]

def _huo_gui(ctx: ShenshaContext) -> list[Branch]:
    """火鬼: 春午, 夏酉, 秋子, 冬卯."""
    season, _ = _get_season_branch(ctx.month.branch)
    m = {"春": Branch.WU, "夏": Branch.YOU, "秋": Branch.ZI, "冬": Branch.MAO}
    return [m[season]]

def _sang_che(ctx: ShenshaContext) -> list[Branch]:
    """丧车: 春酉, 夏子, 秋卯, 冬午."""
    season, _ = _get_season_branch(ctx.month.branch)
    m = {"春": Branch.YOU, "夏": Branch.ZI, "秋": Branch.MAO, "冬": Branch.WU}
    return [m[season]]

def _zei_shen(ctx: ShenshaContext) -> list[Branch]:
    """贼神: 春卯, 夏午, 秋酉, 冬子."""
    season, _ = _get_season_branch(ctx.month.branch)
    m = {"春": Branch.MAO, "夏": Branch.WU, "秋": Branch.YOU, "冬": Branch.ZI}
    return [m[season]]

# --- 月煞 (Month-based) ---

def _sheng_qi(ctx: ShenshaContext) -> list[Branch]:
    """生气: month branch + 2."""
    idx = (ctx.month.branch.value + 1) % 12
    return [Branch(idx + 1)]

def _si_qi(ctx: ShenshaContext) -> list[Branch]:
    """死气: month branch + 5."""
    idx = (ctx.month.branch.value + 4) % 12
    return [Branch(idx + 1)]

def _tian_yi(ctx: ShenshaContext) -> list[Branch]:
    """天医: month branch - 2."""
    idx = (ctx.month.branch.value - 3) % 12
    return [Branch(idx + 1)]

def _yue_yan(ctx: ShenshaContext) -> list[Branch]:
    """月厌: 正月(寅)戌, 二月(卯)酉, etc. (month branch - 4)."""
    month_idx = ctx.month.branch.value - 1  # 0-based
    yan_idx = (month_idx * 5) % 12  # simplified formula
    return [Branch(yan_idx + 1)]

def _yue_po(ctx: ShenshaContext) -> list[Branch]:
    """月破: CHONG of month branch."""
    return [CHONG[ctx.month.branch]]

def _xue_ji(ctx: ShenshaContext) -> list[Branch]:
    """血忌: 寅月丑, 卯月未, etc."""
    m = {Branch.YIN: Branch.CHOU, Branch.MAO: Branch.WEI, Branch.CHEN: Branch.YIN,
         Branch.SI: Branch.SHEN, Branch.WU: Branch.MAO, Branch.WEI: Branch.YOU,
         Branch.SHEN: Branch.CHEN, Branch.YOU: Branch.XU, Branch.XU: Branch.SI,
         Branch.HAI: Branch.HAI, Branch.ZI: Branch.WU, Branch.CHOU: Branch.ZI}
    return [m.get(ctx.month.branch, Branch.ZI)]

def _tian_de(ctx: ShenshaContext) -> list[Branch]:
    """天德: 寅月丁(未), 卯月申, 辰月壬(亥), 巳月辛(戌), etc — using branches."""
    m = {Branch.YIN: Branch.WEI, Branch.MAO: Branch.SHEN, Branch.CHEN: Branch.HAI,
         Branch.SI: Branch.XU, Branch.WU: Branch.HAI, Branch.WEI: Branch.JIA,  # 甲→寅
         Branch.SHEN: Branch.CHOU, Branch.YOU: Branch.YIN, Branch.XU: Branch.SI,
         Branch.HAI: Branch.CHEN, Branch.ZI: Branch.SI, Branch.CHOU: Branch.GENG}  # 庚→申
    return [m.get(ctx.month.branch, Branch.SHEN)]

def _yue_de(ctx: ShenshaContext) -> list[Branch]:
    """月德: 寅午戌月丙(巳), 亥卯未月甲(寅), 申子辰月壬(亥), 巳酉丑月庚(申)."""
    group = get_san_he_group(ctx.month.branch)
    # Group leader (帝旺) determines the month virtue
    if group == (Branch.YIN, Branch.WU, Branch.XU):
        return [Branch.SI]  # 丙
    elif group == (Branch.HAI, Branch.MAO, Branch.WEI):
        return [Branch.YIN]  # 甲
    elif group == (Branch.SHEN, Branch.ZI, Branch.CHEN):
        return [Branch.HAI]  # 壬
    else:  # 巳酉丑
        return [Branch.SHEN]  # 庚

def _tian_ma(ctx: ShenshaContext) -> list[Branch]:
    """天马: month branch's 驿马 (month-based post horse)."""
    return [get_yi_ma(ctx.month.branch)]

# --- 旬煞 (Xun-based) ---

def _ding_ma(ctx: ShenshaContext) -> list[Branch]:
    """丁马: 旬中 丁 所在 — the stem 丁 in this 旬."""
    # 丁 = Stem.DING (index 4)
    # 旬首 + 3 (0-based: 0=甲,1=乙,2=丙,3=丁)
    stem_idx = ctx.day.stem.value - 1
    branch_idx = ctx.day.branch.value - 1
    xun_start = (branch_idx - stem_idx) % 12
    ding_idx = (xun_start + 3) % 12
    return [Branch(ding_idx + 1)]

def _xun_shou(ctx: ShenshaContext) -> list[Branch]:
    """旬首: the branch paired with 甲 in this 旬."""
    stem_idx = ctx.day.stem.value - 1
    branch_idx = ctx.day.branch.value - 1
    xun_start = (branch_idx - stem_idx) % 12
    return [Branch(xun_start + 1)]

def _bi_kou(ctx: ShenshaContext) -> list[Branch]:
    """闭口: 癸所在 (旬尾) — 旬首 + 9."""
    stem_idx = ctx.day.stem.value - 1
    branch_idx = ctx.day.branch.value - 1
    xun_start = (branch_idx - stem_idx) % 12
    gui_idx = (xun_start + 9) % 12
    return [Branch(gui_idx + 1)]

# --- 干煞 (Stem-based) ---

def _ri_de(ctx: ShenshaContext) -> list[Branch]:
    """日德."""
    de = {Stem.JIA: Branch.YIN, Stem.YI: Branch.SHEN, Stem.BING: Branch.SI,
          Stem.DING: Branch.HAI, Stem.WU: Branch.SI, Stem.JI: Branch.YIN,
          Stem.GENG: Branch.SHEN, Stem.XIN: Branch.SI, Stem.REN: Branch.HAI,
          Stem.GUI: Branch.SI}
    return [de[ctx.day.stem]]

def _ri_lu(ctx: ShenshaContext) -> list[Branch]:
    """日禄: 临官位."""
    lu = {Stem.JIA: Branch.YIN, Stem.YI: Branch.MAO, Stem.BING: Branch.SI,
          Stem.DING: Branch.WU, Stem.WU: Branch.SI, Stem.JI: Branch.WU,
          Stem.GENG: Branch.SHEN, Stem.XIN: Branch.YOU, Stem.REN: Branch.HAI,
          Stem.GUI: Branch.ZI}
    return [lu[ctx.day.stem]]

def _yang_ren(ctx: ShenshaContext) -> list[Branch]:
    """羊刃: 帝旺位."""
    ren = {Stem.JIA: Branch.MAO, Stem.YI: Branch.YIN, Stem.BING: Branch.WU,
           Stem.DING: Branch.SI, Stem.WU: Branch.WU, Stem.JI: Branch.SI,
           Stem.GENG: Branch.YOU, Stem.XIN: Branch.SHEN, Stem.REN: Branch.ZI,
           Stem.GUI: Branch.HAI}
    return [ren[ctx.day.stem]]

def _mu_ku(ctx: ShenshaContext) -> list[Branch]:
    """墓: day stem's tomb."""
    from .constants import MU_KU
    return [MU_KU[ctx.day.stem]]

def _chang_sheng(ctx: ShenshaContext) -> list[Branch]:
    """长生: day stem's growth position."""
    from .constants import CHANG_SHENG
    return [CHANG_SHENG[ctx.day.stem]]

# --- 支煞 (Branch-based) — key ones ---

def _yi_ma(ctx: ShenshaContext) -> list[Branch]:
    """驿马: 三合局长生位之冲."""
    return [get_yi_ma(ctx.day.branch)]

def _jie_sha(ctx: ShenshaContext) -> list[Branch]:
    """劫煞: 三合局绝位."""
    group = get_san_he_group(ctx.day.branch)
    # 绝 = changsheng - 1 (mod 12)
    meng = SAN_HE_MENG[ctx.day.branch]
    jie = _prev_branch(meng)
    return [jie]

def _zai_sha(ctx: ShenshaContext) -> list[Branch]:
    """灾煞: 三合局胎位 (changsheng - 2)."""
    meng = SAN_HE_MENG[ctx.day.branch]
    idx = (meng.value - 3) % 12
    return [Branch(idx + 1)]

def _hua_gai(ctx: ShenshaContext) -> list[Branch]:
    """华盖: 三合局墓位."""
    group = get_san_he_group(ctx.day.branch)
    # 墓 is the 四季 branch in the group
    for b in group:
        if b in {Branch.CHEN, Branch.XU, Branch.CHOU, Branch.WEI}:
            return [b]
    return []

def _tao_hua(ctx: ShenshaContext) -> list[Branch]:
    """桃花 (咸池): 三合局沐浴位."""
    meng = SAN_HE_MENG[ctx.day.branch]
    idx = meng.value % 12
    return [Branch(idx + 1)]

def _jiang_xing(ctx: ShenshaContext) -> list[Branch]:
    """将星: 三合局帝旺位."""
    from .constants import SAN_HE_ZHONG
    return [SAN_HE_ZHONG[ctx.day.branch]]

def _wang_shen(ctx: ShenshaContext) -> list[Branch]:
    """亡神: 三合局的临官位."""
    meng = SAN_HE_MENG[ctx.day.branch]
    idx = (meng.value) % 12  # +1 from 长生
    return [Branch(idx + 1)]

def _po_sui(ctx: ShenshaContext) -> list[Branch]:
    """破碎: 三合局墓冲 — same as 驿马 for day branch."""
    return [get_yi_ma(ctx.day.branch)]

# Additional 支煞

def _tian_kang(ctx: ShenshaContext) -> list[Branch]:
    """天罡: always 辰."""
    return [Branch.CHEN]

def _he_kui(ctx: ShenshaContext) -> list[Branch]:
    """河魁: always 戌."""
    return [Branch.XU]

def _si_shen(ctx: ShenshaContext) -> list[Branch]:
    """死神: 月厌 + 3."""
    month_idx = ctx.month.branch.value - 1
    yan_idx = (month_idx * 5) % 12
    return [Branch((yan_idx + 3) % 12 + 1)]

def _wu_gui(ctx: ShenshaContext) -> list[Branch]:
    """五鬼: 日干五行的官鬼方."""
    from .constants import STEM_WUXING, WUXING_KE
    day_wx = STEM_WUXING[ctx.day.stem]
    # Find branch whose element 克's day element
    ke_element = [e for e, ke_e in WUXING_KE.items() if ke_e == day_wx]
    if ke_element:
        results: list[Branch] = []
        for b in BRANCH_ORDER:
            from .constants import BRANCH_WUXING
            if BRANCH_WUXING[b] == ke_element[0]:
                results.append(b)
        return results
    return []

def _fu_xing(ctx: ShenshaContext) -> list[Branch]:
    """福星: 日干的食神方."""
    from .constants import STEM_WUXING, WUXING_SHENG
    day_wx = STEM_WUXING[ctx.day.stem]
    # 日干所生之元素
    child_element = WUXING_SHENG[day_wx]
    results: list[Branch] = []
    for b in BRANCH_ORDER:
        from .constants import BRANCH_WUXING
        if BRANCH_WUXING[b] == child_element:
            results.append(b)
    return results

def _tian_wang(ctx: ShenshaContext) -> list[Branch]:
    """天网: branches matching the month general."""
    return []

def _di_wang(ctx: ShenshaContext) -> list[Branch]:
    """地网: 辰戌."""
    return [Branch.CHEN, Branch.XU]


# ─── Build registry ─────────────────────────────────────────────────────────

def create_full_registry() -> ShenshaRegistry:
    reg = ShenshaRegistry()

    # 岁煞
    reg.register("太岁", _tai_sui)
    reg.register("岁破", _sui_po)
    reg.register("病符", _bing_fu)
    reg.register("丧门", _sang_men)
    reg.register("吊客", _diao_ke)
    reg.register("官符", _guan_fu)
    reg.register("小耗", _xiao_hao)
    reg.register("大耗", _da_hao)

    # 季煞
    reg.register("天喜", _tian_xi)
    reg.register("孤辰", _gu_chen)
    reg.register("寡宿", _gua_su)
    reg.register("天赦", _tian_she)
    reg.register("火鬼", _huo_gui)
    reg.register("丧车", _sang_che)
    reg.register("贼神", _zei_shen)

    # 月煞
    reg.register("生气", _sheng_qi)
    reg.register("死气", _si_qi)
    reg.register("天医", _tian_yi)
    reg.register("月厌", _yue_yan)
    reg.register("月破", _yue_po)
    reg.register("血忌", _xue_ji)
    reg.register("天德", _tian_de)
    reg.register("月德", _yue_de)
    reg.register("天马", _tian_ma)

    # 旬煞
    reg.register("丁马", _ding_ma)
    reg.register("旬首", _xun_shou)
    reg.register("闭口", _bi_kou)

    # 干煞
    reg.register("日德", _ri_de)
    reg.register("日禄", _ri_lu)
    reg.register("羊刃", _yang_ren)
    reg.register("墓", _mu_ku)
    reg.register("长生", _chang_sheng)

    # 支煞
    reg.register("驿马", _yi_ma)
    reg.register("劫煞", _jie_sha)
    reg.register("灾煞", _zai_sha)
    reg.register("华盖", _hua_gai)
    reg.register("桃花", _tao_hua)
    reg.register("将星", _jiang_xing)
    reg.register("亡神", _wang_shen)
    reg.register("破碎", _po_sui)
    reg.register("天罡", _tian_kang)
    reg.register("河魁", _he_kui)
    reg.register("死神", _si_shen)
    reg.register("五鬼", _wu_gui)
    reg.register("福星", _fu_xing)
    reg.register("地网", _di_wang)

    return reg


# Module-level singleton
SHENSHA_REGISTRY = create_full_registry()
