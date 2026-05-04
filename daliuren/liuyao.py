"""
六爻 (Liu Yao) — Core computation engine.

Casts hexagrams, assigns 纳甲/六亲/六兽, computes 用神 and 应期.
Supports time-based casting (时间起卦) and true solar time.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional

from .liuyao_data import (
    HEXAGRAMS, HexagramData, PURE_HEXAGRAM_NAJIA,
    BRANCH_WUXING_MAP, STEM_WUXING_MAP, BRANCH_ORDER_LIST,
    TRIGRAM_NAMES, TRIGRAM_SYMBOL, TRIGRAM_WUXING,
    WUXING_SHENG, WUXING_KE,
    compute_liuqin, get_liushen, get_chang_sheng,
    YONGSHEN_MAP, get_chong_branch, get_liuhe_branch, get_sanhe_branches,
)

# Stem/Branch order for sexagenary cycle
STEMS = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
BRANCHES = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]


@dataclass
class YaoLine:
    """A single Yao (爻) in a hexagram with full annotations."""
    position: int           # 1-6 (初爻=1, 上爻=6)
    is_yang: bool           # True=阳⚊, False=阴⚋
    is_changing: bool       # True if 动爻 (老阳→阴 or 老阴→阳)
    changes_to_yang: bool   # What this line changes to (if changing)
    gan: str = ""           # 纳甲天干
    zhi: str = ""           # 纳甲地支
    liuqin: str = ""        # 六亲 (父母/兄弟/官鬼/妻财/子孙)
    liushen: str = ""       # 六神/六兽 (青龙/朱雀/...)
    chang_sheng: str = ""   # 十二长生 state for this line's branch vs day stem
    shi_ying: str = ""      # "世" / "应" / ""
    yao_ci: str = ""        # 爻辞

    @property
    def yao_label(self) -> str:
        """Human-readable yao type."""
        if self.is_changing:
            return "老阳⚌" if self.is_yang else "老阴⚍"
        return "少阳⚊" if self.is_yang else "少阴⚋"

    @property
    def position_name(self) -> str:
        names = {1: "初爻", 2: "二爻", 3: "三爻", 4: "四爻", 5: "五爻", 6: "上爻"}
        return names.get(self.position, f"第{self.position}爻")

    @property
    def line_wuxing(self) -> str:
        return BRANCH_WUXING_MAP.get(self.zhi, "")

    @property
    def stem_wuxing(self) -> str:
        return STEM_WUXING_MAP.get(self.gan, "")


@dataclass
class LiuYaoChart:
    """Complete 六爻 divination chart."""
    input_datetime: datetime
    four_pillars: dict  # year/month/day/hour StemBranch objects from Da Liu Ren
    day_stem: str
    day_branch: str

    # Original hexagram (本卦)
    original_gua: HexagramData
    original_lines: list[YaoLine] = field(default_factory=list)

    # Changed hexagram (变卦) — None if no changing lines
    changed_gua: Optional[HexagramData] = None
    changed_lines: list[YaoLine] = field(default_factory=list)

    # Which lines changed (1-indexed)
    changing_lines: list[int] = field(default_factory=list)

    # Inter-hexagram (互卦) for richer analysis
    mutual_gua_name: str = ""
    mutual_gua_desc: str = ""

    # Computed
    yongshen: str = ""         # 用神 (which 六亲 to focus on)
    yongshen_positions: list[int] = field(default_factory=list)  # 用神所在爻位


def _find_gua_by_trigrams(lower: int, upper: int) -> HexagramData:
    """Find a hexagram by its lower and upper trigram indices."""
    target_bits = (upper << 3) | lower
    for gua in HEXAGRAMS.values():
        if gua.yao_bits == target_bits:
            return gua
    # Should never happen
    return HEXAGRAMS[1]


def _get_hexagram_changed(original: HexagramData, changing: list[int]) -> HexagramData:
    """Get the changed hexagram (变卦) by flipping the changing lines."""
    new_bits = original.yao_bits
    for pos in changing:
        bit = 1 << (pos - 1)
        if new_bits & bit:
            new_bits &= ~bit  # yang → yin
        else:
            new_bits |= bit   # yin → yang
    return _find_gua_by_trigrams(new_bits & 0x7, (new_bits >> 3) & 0x7)


def _get_mutual_gua(original: HexagramData) -> tuple[str, str, HexagramData]:
    """
    Get the mutual hexagram (互卦).
    互卦 is formed by: lines 234 as lower trigram, lines 345 as upper trigram.
    """
    bits = original.yao_bits
    # Lower trigram of mutual gua = lines 2,3,4 of original
    lower_mutual = (bits >> 1) & 0x7
    # Upper trigram of mutual gua = lines 3,4,5 of original
    upper_mutual = (bits >> 2) & 0x7
    gua = _find_gua_by_trigrams(lower_mutual, upper_mutual)
    return TRIGRAM_SYMBOL[lower_mutual] + TRIGRAM_SYMBOL[upper_mutual], gua.name, gua


def _determine_changing_line(year_zhi: str, month_num: int, day_num: int,
                              hour_zhi: str) -> int:
    """
    Determine which line is the 动爻 (changing line).
    Formula: (年支序数 + 农历月 + 农历日 + 时支序数) ÷ 6, remainder = changing line.
    Remainder 0 → line 6.
    """
    year_idx = BRANCHES.index(year_zhi) + 1  # 1-indexed
    hour_idx = BRANCHES.index(hour_zhi) + 1   # 1-indexed
    total = year_idx + month_num + day_num + hour_idx
    remainder = total % 6
    return remainder if remainder != 0 else 6


def _determine_multi_changing(year_zhi: str, month_num: int, day_num: int,
                               hour_zhi: str, day_stem: str) -> list[int]:
    """
    Determine changing lines (动爻) using a more nuanced method.

    Uses the total sum to determine how many lines change and which ones:
    - Sum of all numbers determines the primary line
    - Additional lines may change based on month/day stem interactions
    - This provides richer interpretation than single-line change

    Returns list of changing line positions (1-6).
    """
    year_idx = BRANCHES.index(year_zhi) + 1
    hour_idx = BRANCHES.index(hour_zhi) + 1
    total = year_idx + month_num + day_num + hour_idx

    # Primary changing line
    primary = total % 6
    if primary == 0:
        primary = 6

    changing = [primary]

    # If the sum is large enough, add a second changing line
    if total > 20:
        second = (total + month_num) % 6
        if second == 0:
            second = 6
        if second != primary:
            changing.append(second)

    # If very strong (total > 30), add a third line
    if total > 30:
        third = (total + day_num) % 6
        if third == 0:
            third = 6
        if third not in changing:
            changing.append(third)

    return sorted(set(changing))


def cast_liuyao(dt: datetime, four_pillars: dict,
                use_true_solar: bool = False,
                longitude: float = 120.0,
                flexible_hour: int = 0) -> LiuYaoChart:
    """
    Cast a 六爻 divination chart.

    Args:
        dt: The datetime (after true solar time correction if applicable).
        four_pillars: Pre-computed 四柱 from Da Liu Ren system.
        use_true_solar: Whether true solar time is being used.
        longitude: Longitude for true solar time.
        flexible_hour: 活时 offset in minutes.
    """

    # Apply flexible hour if provided
    if flexible_hour != 0:
        dt = dt + timedelta(minutes=flexible_hour)

    # Apply true solar time correction
    if use_true_solar:
        from .calendar_utils import to_true_solar_time
        dt = to_true_solar_time(dt, longitude)

    # Extract day and hour info from four pillars
    day_stem = str(four_pillars['day'])[0]
    day_branch = str(four_pillars['day'])[1]
    year_zhi = str(four_pillars['year'])[1]
    hour_zhi = str(four_pillars['hour'])[1]
    month_zhi = str(four_pillars['month'])[1]

    # Month number (lunar calendar approximation)
    month_num = dt.month

    # Day number
    day_num = dt.day

    # Determine upper and lower trigrams for the original hexagram
    # 时间起卦法 (Time-based hexagram casting):
    # Upper trigram: (年支序 + 月数 + 日数) mod 8
    # Lower trigram: (年支序 + 月数 + 日数 + 时支序) mod 8
    year_idx = BRANCHES.index(year_zhi) + 1
    hour_idx = BRANCHES.index(hour_zhi) + 1

    upper_sum = year_idx + month_num + day_num
    lower_sum = year_idx + month_num + day_num + hour_idx

    upper_trigram = upper_sum % 8  # 0=坤,1=艮,2=坎,3=巽,4=震,5=离,6=兑,7=乾
    lower_trigram = lower_sum % 8

    # Find the original hexagram
    original_gua = _find_gua_by_trigrams(lower_trigram, upper_trigram)

    # Determine changing lines
    changing_lines = _determine_multi_changing(
        year_zhi, month_num, day_num, hour_zhi, day_stem
    )

    # Get changed hexagram if there are changing lines
    # Check if at least one changing line actually produces a change
    has_real_change = False
    for pos in changing_lines:
        is_yang = bool(original_gua.yao_bits >> (pos - 1) & 1)
        # In time-based casting, we consider all computed changing lines as real changes
        has_real_change = True
        break

    changed_gua = None
    if has_real_change:
        changed_gua = _get_hexagram_changed(original_gua, changing_lines)

    # Get mutual hexagram
    mutual_symbol, mutual_name, mutual_gua = _get_mutual_gua(original_gua)

    # Build the line structures
    original_lines = _build_lines(original_gua, changing_lines, day_stem, changed_gua)

    # Build changed lines (if any)
    changed_lines_list = []
    if changed_gua:
        changed_gua_changing = []  # No changing in the changed hexagram
        changed_lines_list = _build_lines(changed_gua, [], day_stem, None)

    chart = LiuYaoChart(
        input_datetime=dt,
        four_pillars=four_pillars,
        day_stem=day_stem,
        day_branch=day_branch,
        original_gua=original_gua,
        original_lines=original_lines,
        changed_gua=changed_gua,
        changed_lines=changed_lines_list,
        changing_lines=changing_lines,
        mutual_gua_name=mutual_name,
        mutual_gua_desc=f"{mutual_symbol} {mutual_name}（{TRIGRAM_WUXING[mutual_gua.lower_trigram]}"
                        f"{TRIGRAM_WUXING[mutual_gua.upper_trigram]}互相作用）",
        yongshen="",
        yongshen_positions=[],
    )

    return chart


def _build_lines(gua: HexagramData, changing_lines: list[int], day_stem: str,
                 changed_gua: Optional[HexagramData]) -> list[YaoLine]:
    """Build annotated line list for a hexagram."""
    najia = PURE_HEXAGRAM_NAJIA[gua.palace]
    liushen = get_liushen(day_stem)

    lines = []
    for i in range(6):
        pos = i + 1
        is_yang = bool(gua.yao_bits >> i & 1)
        is_changing = pos in changing_lines

        # If this line is changing, what does it change to?
        changes_to_yang = is_yang
        if is_changing:
            changes_to_yang = not is_yang

        # 纳甲
        gan, zhi = najia[i]

        # 六亲
        liuqin = compute_liuqin(gua.palace_wuxing, zhi)

        # 六神
        shen = liushen[i]

        # 十二长生 for the branch vs day stem
        chang_sheng = get_chang_sheng(day_stem, zhi)

        # 世应
        shi_ying = ""
        if pos == gua.shi:
            shi_ying = "世"
        elif pos == gua.ying:
            shi_ying = "应"

        # 爻辞
        yao_ci = gua.yao_ci[i]

        line = YaoLine(
            position=pos,
            is_yang=is_yang,
            is_changing=is_changing,
            changes_to_yang=changes_to_yang,
            gan=gan,
            zhi=zhi,
            liuqin=liuqin,
            liushen=shen,
            chang_sheng=chang_sheng,
            shi_ying=shi_ying,
            yao_ci=yao_ci,
        )
        lines.append(line)

    return lines


def get_yongshen(chart: LiuYaoChart, question_type: str) -> list[int]:
    """
    Find which line positions contain the 用神 for the given question type.
    Returns list of line positions (1-6).
    """
    yongshen_type = YONGSHEN_MAP.get(question_type)
    if not yongshen_type:
        return []

    positions = []
    for line in chart.original_lines:
        if line.liuqin == yongshen_type:
            positions.append(line.position)
    return positions


def compute_yongshen_analysis(chart: LiuYaoChart, question_type: str) -> dict:
    """
    Analyze the 用神 status including:
    - Whether it appears and where
    - Its strength (月建, 日建, 十二长生)
    - Whether it's on 世爻, 应爻, or a 动爻
    """
    yongshen_type = YONGSHEN_MAP.get(question_type)
    if not yongshen_type:
        return {"type": None, "positions": [], "analysis": "未指定用神类型"}

    day_stem = chart.day_stem
    day_branch = chart.day_branch
    month_zhi = chart.four_pillars['month'].branch if hasattr(chart.four_pillars['month'], 'branch') else "子"
    if hasattr(chart.four_pillars['month'], 'branch'):
        month_zhi = chart.four_pillars['month'].branch
    else:
        month_zhi = str(chart.four_pillars['month'])[1]

    positions = []
    details = []

    for line in chart.original_lines:
        if line.liuqin == yongshen_type:
            positions.append(line.position)

            # Strength analysis
            chang_sheng = line.chang_sheng
            month_wx = BRANCH_WUXING_MAP.get(month_zhi, "")
            line_wx = line.line_wuxing

            # Month strength
            month_strength = ""
            if WUXING_SHENG.get(month_wx) == line_wx:
                month_strength = "月建生之，有力"
            elif WUXING_KE.get(month_wx) == line_wx:
                month_strength = "月建克之，无力"
            elif month_wx == line_wx:
                month_strength = "月建同气，当令而旺"
            elif WUXING_SHENG.get(line_wx) == month_wx:
                month_strength = "泄于月建，有耗"
            elif WUXING_KE.get(line_wx) == month_wx:
                month_strength = "耗于月建，微利"
            else:
                month_strength = "月建无特殊作用"

            # Day strength
            day_wx = BRANCH_WUXING_MAP.get(day_branch, "")
            day_strength = ""
            if WUXING_SHENG.get(day_wx) == line_wx:
                day_strength = "日建生之，吉利"
            elif WUXING_KE.get(day_wx) == line_wx:
                day_strength = "日建克之，不利"
            elif day_wx == line_wx:
                day_strength = "日建同气，临日旺相"
            elif WUXING_SHENG.get(line_wx) == day_wx:
                day_strength = "泄于日建"
            elif WUXING_KE.get(line_wx) == day_wx:
                day_strength = "耗于日建"
            else:
                day_strength = "日建无特殊作用"

            # Position significance
            position_note = ""
            if line.shi_ying == "世":
                position_note = "★ 用神临世爻 — 所问之事与自身直接相关，主动权在我手中，事情可期。"
            elif line.shi_ying == "应":
                position_note = "★ 用神临应爻 — 事情的关键在对方或外部环境，自身需要依靠他人。"
            if line.is_changing:
                position_note += " ★ 用神发动 — 所问之事正在变化中，有明确的动向。"
            if line.chang_sheng in ("长生", "临官", "帝旺", "冠带"):
                position_note += f" 十二长生在「{chang_sheng}」之位，气势强盛。"

            details.append({
                "position": line.position,
                "position_name": line.position_name,
                "gan": line.gan,
                "zhi": line.zhi,
                "liushen": line.liushen,
                "chang_sheng": chang_sheng,
                "month_strength": month_strength,
                "day_strength": day_strength,
                "position_note": position_note,
                "shi_ying": line.shi_ying,
            })

    return {
        "type": yongshen_type,
        "positions": positions,
        "details": details,
        "found": len(positions) > 0,
    }
