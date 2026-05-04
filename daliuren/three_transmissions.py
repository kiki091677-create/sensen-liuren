"""
Three Transmissions (三传) via the Nine Schools (九宗门) engine.

This is the most algorithmically complex module in Da Liu Ren.
It determines the 初传, 中传, 末传 branches from the Four Lessons
and Heaven/Earth plate configuration, classifying them by school name.
"""

from dataclasses import dataclass
from .constants import (
    Stem, Branch, STEM_LODGE, STEM_COMBINE,
    BRANCH_WUXING, WUXING_KE,
    STEM_YIN_YANG, BRANCH_YIN_YANG,
    CHONG, XING, SELF_XING,
    LIU_HE, SAN_HE_MENG, SAN_HE_GROUPS, BRANCH_ORDER,
    SI_MENG, SI_ZHONG, SI_JI,
    get_yi_ma, branch_category,
)
from .models import FourLessons, ThreeTransmissions


# ─── Helper types ───────────────────────────────────────────────────────────

@dataclass
class _Conquer:
    """A single conquer (克/贼) relationship found in the Four Lessons."""
    lesson: int          # 1-4
    etype: str           # "贼" (下克上) or "克" (上克下)
    heaven: Branch       # the conquering heaven branch (= upper god, 上神)
    earth: Branch        # the lower god position (下神所在的地位)


@dataclass
class _Remote:
    """A remote conquer (遥克) relationship."""
    lesson: int
    etype: str           # "蒿矢" (神克日) or "弹射" (日克神)
    heaven: Branch


# ─── Standard progression ───────────────────────────────────────────────────

def _default_zhong_mo(chu_chuan: Branch,
                      earth_to_heaven: dict[Branch, Branch],
                      heaven_to_earth: dict[Branch, Branch]) -> tuple[Branch, Branch]:
    """Standard: 中传 = 天盘[初传之地位], 末传 = 天盘[中传之地位]."""
    chu_earth = heaven_to_earth[chu_chuan]
    zhong = earth_to_heaven[chu_earth]
    zhong_earth = heaven_to_earth[zhong]
    mo = earth_to_heaven[zhong_earth]
    return zhong, mo


# ─── Find conquer relationships ─────────────────────────────────────────────

def _find_conquers(lessons: FourLessons,
                   day_stem: Stem, day_branch: Branch,
                   earth_to_heaven: dict[Branch, Branch]) -> list[_Conquer]:
    """
    Find all 上下克 relationships in the four lessons.
    下克上 = "贼" (thief), 上克下 = "克" (conquer).
    """
    lodge = STEM_LODGE[day_stem]

    lesson_data = [
        (1, lodge, lessons.gan_yang),
        (2, lessons.gan_yang, lessons.gan_yin),
        (3, day_branch, lessons.zhi_yang),
        (4, lessons.zhi_yang, lessons.zhi_yin),
    ]

    results: list[_Conquer] = []
    for num, lower, upper in lesson_data:
        lower_wx = BRANCH_WUXING[lower]
        upper_wx = BRANCH_WUXING[upper]

        if WUXING_KE[lower_wx] == upper_wx:  # 下克上 -> 贼
            results.append(_Conquer(lesson=num, etype="贼", heaven=upper, earth=lower))
        elif WUXING_KE[upper_wx] == lower_wx:  # 上克下 -> 克
            results.append(_Conquer(lesson=num, etype="克", heaven=upper, earth=lower))

    return results


def _find_remote_conquers(lessons: FourLessons,
                          day_stem: Stem) -> list[_Remote]:
    """Find remote conquer (遥克): 神克日 or 日克神."""
    day_wx = _stem_wuxing(day_stem)
    results: list[_Remote] = []
    branches = [lessons.gan_yang, lessons.gan_yin, lessons.zhi_yang, lessons.zhi_yin]

    for i, heaven in enumerate(branches):
        h_wx = BRANCH_WUXING[heaven]
        if WUXING_KE[h_wx] == day_wx:  # 神克日 -> 蒿矢
            results.append(_Remote(lesson=i + 1, etype="蒿矢", heaven=heaven))
        elif WUXING_KE[day_wx] == h_wx:  # 日克神 -> 弹射
            results.append(_Remote(lesson=i + 1, etype="弹射", heaven=heaven))

    return results


def _stem_wuxing(stem: Stem) -> str:
    from .constants import STEM_WUXING
    return STEM_WUXING[stem]


# ─── Count unique lesson branches ───────────────────────────────────────────

def _unique_lesson_count(lessons: FourLessons) -> int:
    """Count unique heaven branches among the four lessons."""
    return len({lessons.gan_yang, lessons.gan_yin, lessons.zhi_yang, lessons.zhi_yin})


# ─── 涉害 trace damage depth ────────────────────────────────────────────────

def _trace_damage(home: Branch, start_earth: Branch,
                  earth_to_heaven: dict[Branch, Branch],
                  heaven_to_earth: dict[Branch, Branch]) -> int:
    """
    涉害深度: from start_earth, trace the heaven plate chain back to `home`.
    Count how many times the heaven branch's element 克's the earth branch.
    """
    current = start_earth
    damage = 0
    visited: set[Branch] = set()

    for _ in range(24):  # safety limit
        if current in visited:
            break
        visited.add(current)

        if current == home:
            break

        heaven_at = earth_to_heaven[current]
        if WUXING_KE[BRANCH_WUXING[heaven_at]] == BRANCH_WUXING[current]:
            damage += 1

        current = heaven_to_earth[heaven_at]

    return damage


# ─── Nine Schools methods ───────────────────────────────────────────────────

def _zeike_method(conquers: list[_Conquer],
                  earth_to_heaven: dict[Branch, Branch],
                  heaven_to_earth: dict[Branch, Branch]) -> ThreeTransmissions:
    """贼克法: Exactly one conquer relationship."""
    c = conquers[0]
    chu = c.heaven
    zhong, mo = _default_zhong_mo(chu, earth_to_heaven, heaven_to_earth)
    school = "重审" if c.etype == "贼" else "元首"
    return ThreeTransmissions(chu, zhong, mo, school)


def _biyong_shehai(conquers: list[_Conquer],
                   day_stem: Stem,
                   earth_to_heaven: dict[Branch, Branch],
                   heaven_to_earth: dict[Branch, Branch]) -> ThreeTransmissions:
    """比用法 + 涉害法 (escalates when 比用 cannot distinguish)."""

    # Step 1: Prefer 贼 over 克
    zei = [c for c in conquers if c.etype == "贼"]
    candidates = zei if zei else conquers

    # Step 2: Filter by yin-yang matching
    stem_is_yang = STEM_YIN_YANG[day_stem]

    matching = [c for c in candidates if BRANCH_YIN_YANG[c.heaven] == stem_is_yang]
    if len(matching) == 1:
        c = matching[0]
        chu = c.heaven
        zhong, mo = _default_zhong_mo(chu, earth_to_heaven, heaven_to_earth)
        return ThreeTransmissions(chu, zhong, mo, "知一")

    if not matching:
        matching = candidates  # 俱不比: use all

    # Step 3: 涉害 — compute damage depth
    scored: list[tuple[int, _Conquer]] = []
    for c in matching:
        home = c.heaven  # each branch's "home" is its own earth position
        start = heaven_to_earth[c.heaven]
        depth = _trace_damage(home, start, earth_to_heaven, heaven_to_earth)
        scored.append((depth, c))

    max_depth = max(s[0] for s in scored)
    top = [s for s in scored if s[0] == max_depth]

    if len(top) == 1:
        c = top[0][1]
        chu = c.heaven
        zhong, mo = _default_zhong_mo(chu, earth_to_heaven, heaven_to_earth)
        return ThreeTransmissions(chu, zhong, mo, "涉害")

    # Step 4: Equal damage — use 孟仲季 priority
    # 孟 (寅申巳亥) > 仲 (子午卯酉) > 季 (辰戌丑未)
    top.sort(key=lambda x: branch_category(x[1].heaven))
    best_cat = branch_category(top[0][1].heaven)
    same_cat = [t for t in top if branch_category(t[1].heaven) == best_cat]

    c = same_cat[0][1]
    chu = c.heaven
    zhong, mo = _default_zhong_mo(chu, earth_to_heaven, heaven_to_earth)

    # Determine sub-school
    if best_cat == 1:  # 孟
        sub = "见机"
    elif best_cat == 2:  # 仲
        sub = "察微"
    else:  # 季
        sub = "缀瑕"

    return ThreeTransmissions(chu, zhong, mo, "涉害", sub)


def _yaoke_method(remotes: list[_Remote],
                  day_stem: Stem,
                  earth_to_heaven: dict[Branch, Branch],
                  heaven_to_earth: dict[Branch, Branch]) -> ThreeTransmissions:
    """遥克法: No up-down conquer, but remote conquer exists."""
    # Prefer 蒿矢 over 弹射
    haoshi = [r for r in remotes if r.etype == "蒿矢"]
    candidates = haoshi if haoshi else remotes

    # Filter by yin-yang
    stem_is_yang = STEM_YIN_YANG[day_stem]
    matching = [c for c in candidates if BRANCH_YIN_YANG[c.heaven] == stem_is_yang]
    if not matching:
        matching = candidates

    # Prefer from 二课 (lesson 2) if multiple
    if len(matching) > 1:
        for c in matching:
            if c.lesson == 2:  # 干阴
                r = c
                break
        else:
            r = matching[0]
    else:
        r = matching[0]

    chu = r.heaven
    zhong, mo = _default_zhong_mo(chu, earth_to_heaven, heaven_to_earth)
    school = r.etype  # 蒿矢 or 弹射
    if school == "弹射":
        school = "弹射"
    return ThreeTransmissions(chu, zhong, mo, school)


def _maoxing_method(day_stem: Stem,
                    lessons: FourLessons,
                    earth_to_heaven: dict[Branch, Branch],
                    heaven_to_earth: dict[Branch, Branch]) -> ThreeTransmissions:
    """昴星法: 4 complete lessons, no conquer, no remote conquer."""
    stem_is_yang = STEM_YIN_YANG[day_stem]

    if stem_is_yang:  # 阳日 (刚日)
        # 初传 = 地盘酉之上神
        chu = earth_to_heaven[Branch.YOU]
        zhong = lessons.zhi_yang
        mo = lessons.gan_yang
        school = "虎视"
    else:  # 阴日 (柔日)
        # 初传 = 天盘酉之下神
        chu = heaven_to_earth[Branch.YOU]
        zhong = lessons.gan_yang
        mo = lessons.zhi_yang
        school = "冬蛇掩目"

    return ThreeTransmissions(chu, zhong, mo, school)


def _bieze_method(day_stem: Stem,
                  day_branch: Branch,
                  lessons: FourLessons,
                  earth_to_heaven: dict[Branch, Branch]) -> ThreeTransmissions:
    """别责法: 3 unique lessons (4 lessons, 2 identical)."""
    stem_is_yang = STEM_YIN_YANG[day_stem]

    if stem_is_yang:  # 阳日
        combine_stem = STEM_COMBINE[day_stem]   # 合干
        combine_lodge = STEM_LODGE[combine_stem]  # 寄宫
        chu = earth_to_heaven[combine_lodge]
    else:  # 阴日
        meng = SAN_HE_MENG[day_branch]  # 三合之孟位
        chu = earth_to_heaven[meng]

    zhong = lessons.gan_yang
    mo = lessons.gan_yang
    return ThreeTransmissions(chu, zhong, mo, "别责")


def _bazhuan_method(day_stem: Stem,
                    lessons: FourLessons,
                    earth_to_heaven: dict[Branch, Branch],
                    heaven_to_earth: dict[Branch, Branch]) -> ThreeTransmissions:
    """八专法: 2 unique lessons (干支同位 or degenerate)."""
    stem_is_yang = STEM_YIN_YANG[day_stem]
    gan_yang = lessons.gan_yang

    if stem_is_yang:
        # 阳日: 顺数三位
        chu_idx = (gan_yang.value - 1 + 3) % 12
        chu = Branch(chu_idx + 1)
    else:
        # 阴日: 逆数三位
        chu_idx = (gan_yang.value - 1 - 3) % 12
        chu = Branch(chu_idx + 1)

    zhong = lessons.gan_yang
    mo = lessons.gan_yang

    return ThreeTransmissions(chu, zhong, mo, "八专")


def _fuyin_method(day_stem: Stem,
                  day_branch: Branch,
                  lessons: FourLessons,
                  conquers: list[_Conquer],
                  earth_to_heaven: dict[Branch, Branch],
                  heaven_to_earth: dict[Branch, Branch]) -> ThreeTransmissions:
    """伏吟法: 天地盘同位."""
    stem_is_yang = STEM_YIN_YANG[day_stem]

    if conquers:
        # 有克: 用贼克/比用/涉害确定初传
        if len(conquers) == 1:
            chu = conquers[0].heaven
        else:
            result = _biyong_shehai(conquers, day_stem, earth_to_heaven, heaven_to_earth)
            chu = result.chu_chuan

        # 中传/末传用刑
        zhong = XING.get(chu, chu)
        if chu in SELF_XING:
            # 自刑: 阳日取支上, 阴日取干上
            zhong = lessons.zhi_yang if stem_is_yang else lessons.gan_yang

        mo = XING.get(zhong, zhong)
        if zhong in SELF_XING:
            mo = CHONG.get(zhong, zhong)

        school = "不虞"
    else:
        # 无克
        if stem_is_yang:
            chu = lessons.gan_yang   # 自任
            school = "自任"
        else:
            chu = lessons.zhi_yang   # 自信
            school = "自信"

        zhong = XING.get(chu, chu)
        if chu in SELF_XING:
            zhong = lessons.zhi_yang if stem_is_yang else lessons.gan_yang

        mo = XING.get(zhong, zhong)
        if zhong in SELF_XING:
            mo = CHONG.get(zhong, zhong)

    return ThreeTransmissions(chu, zhong, mo, school)


def _fanyin_method(day_stem: Stem,
                   day_branch: Branch,
                   lessons: FourLessons,
                   conquers: list[_Conquer],
                   earth_to_heaven: dict[Branch, Branch],
                   heaven_to_earth: dict[Branch, Branch]) -> ThreeTransmissions:
    """反吟法: 天地盘相冲."""
    if conquers:
        # 有克: 无依课
        if len(conquers) == 1:
            chu = conquers[0].heaven
        else:
            result = _biyong_shehai(conquers, day_stem, earth_to_heaven, heaven_to_earth)
            chu = result.chu_chuan

        # In 反吟, earth_to_heaven[x] = CHONG[x]
        zhong = CHONG[heaven_to_earth[chu]]  # = earth_to_heaven[heaven_to_earth[chu]] = CHONG[heaven_to_earth[chu]]
        # Actually: 中传 = 天盘[初传_地] = CHONG[初传_地], 末传 = 天盘[中传_地] = CHONG[中传_地] = CHONG[CHONG[初传_地]] = 初传
        mo = chu
        return ThreeTransmissions(chu, zhong, mo, "无依")
    else:
        # 无克: 井栏射 (only for specific days)
        # 丁丑, 己丑, 辛丑, 丁未, 己未, 辛未
        chu = get_yi_ma(day_branch)
        zhong = lessons.zhi_yang
        mo = lessons.gan_yang
        return ThreeTransmissions(chu, zhong, mo, "井栏射")


# ─── Main entry point ───────────────────────────────────────────────────────

def compute_three_transmissions(
    day_stem: Stem,
    day_branch: Branch,
    lessons: FourLessons,
    earth_to_heaven: dict[Branch, Branch],
    heaven_to_earth: dict[Branch, Branch],
    month_general: Branch,
    divination_hour: Branch,
) -> ThreeTransmissions:
    """
    Compute the Three Transmissions (三传) using the Nine Schools (九宗门).

    Returns a ThreeTransmissions dataclass with 初传, 中传, 末传 and school name.
    """

    # Check 伏吟 (earth == heaven everywhere)
    is_fuyin = (month_general == divination_hour)

    # Check 反吟 (every heaven branch == CHONG[earth])
    is_fanyin = (CHONG[month_general] == divination_hour)

    # Find conquer relationships
    conquers = _find_conquers(lessons, day_stem, day_branch, earth_to_heaven)

    # ── 伏吟 ──
    if is_fuyin:
        return _fuyin_method(day_stem, day_branch, lessons, conquers,
                            earth_to_heaven, heaven_to_earth)

    # ── 反吟 ──
    if is_fanyin:
        return _fanyin_method(day_stem, day_branch, lessons, conquers,
                             earth_to_heaven, heaven_to_earth)

    # ── 贼克 (single conquer) ──
    if len(conquers) == 1:
        return _zeike_method(conquers, earth_to_heaven, heaven_to_earth)

    # ── 比用/涉害 (multiple conquers) ──
    if len(conquers) >= 2:
        return _biyong_shehai(conquers, day_stem, earth_to_heaven, heaven_to_earth)

    # ── 遥克 (no up-down conquer, check remote) ──
    remotes = _find_remote_conquers(lessons, day_stem)
    if remotes:
        return _yaoke_method(remotes, day_stem, earth_to_heaven, heaven_to_earth)

    # ── 别责/八专/昴星 (no conquer at all) ──
    unique_count = _unique_lesson_count(lessons)

    if unique_count == 3:
        return _bieze_method(day_stem, day_branch, lessons, earth_to_heaven)

    if unique_count == 2:
        return _bazhuan_method(day_stem, lessons, earth_to_heaven, heaven_to_earth)

    # ── 昴星 (default: 4 unique lessons, no conquer) ──
    return _maoxing_method(day_stem, lessons, earth_to_heaven, heaven_to_earth)
