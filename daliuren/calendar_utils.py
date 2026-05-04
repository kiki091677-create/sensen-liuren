"""
Chinese calendar utilities: Julian Day conversion, Four Pillars computation,
solar term lookup, and month general determination.
"""

import math
from datetime import datetime
from .constants import (
    Stem, Branch,
    WU_HU_BASE, WU_SHU_BASE,
    BRANCH_ORDER,
    ZHONG_QI_TO_MONTH_GENERAL,
    STEM_NAMES, BRANCH_NAMES,
)
from .models import StemBranch
from .solar_terms import (
    _gregorian_to_jd, load_solar_term_cache, precompute_solar_terms, get_or_compute_solar_term,
)


def gregorian_to_jd(year: int, month: int, day: int, hour: int = 12, minute: int = 0) -> float:
    """
    Convert a Gregorian date/time to Julian Day number.
    Uses the standard astronomical formula.
    """
    a = (14 - month) // 12
    y = year + 4800 - a
    m = month + 12 * a - 3
    jdn = day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045
    # JD starts at noon UT, so (hour-12)/24 + minute/1440
    jd = jdn + (hour - 12) / 24.0 + minute / 1440.0
    return jd


def jd_to_sexagenary_day(jd: float) -> int:
    """
    Returns the sexagenary day index (0-59) for a given JD.
    Verified: JD 2451545 (Jan 1, 2000 12:00 UT) = 戊午 day (index 54).
    """
    return (int(jd + 0.5) + 49) % 60


def sexagenary_to_stem_branch(index: int) -> StemBranch:
    """Convert a 0-59 sexagenary index to StemBranch."""
    from .constants import JIA_ZI_CYCLE
    stem, branch = JIA_ZI_CYCLE[index]
    return StemBranch(stem, branch)


def compute_day_pillar(jd: float) -> StemBranch:
    """Compute the day pillar (日柱) from a Julian Day."""
    idx = jd_to_sexagenary_day(jd)
    return sexagenary_to_stem_branch(idx)


def compute_hour_pillar(day_stem: Stem, hour_branch_idx: int) -> StemBranch:
    """
    Compute the hour pillar (时柱).

    hour_branch_idx: 0-based branch index (0=子 for 23:00-01:00, 1=丑 for 01:00-03:00, ...)
    day_stem: the heavenly stem of the day pillar
    """
    base = WU_SHU_BASE[day_stem]  # 五鼠遁基数 (1-based stem index)
    stem_idx = (base - 1 + hour_branch_idx) % 10
    stem = Stem(stem_idx + 1)
    branch = Branch(hour_branch_idx + 1)
    return StemBranch(stem, branch)


def get_hour_branch_idx(hour: int) -> int:
    """
    Convert a 24-hour clock hour to the earthly branch index (0-based).
    23:00-00:59 -> 子 (0), 01:00-02:59 -> 丑 (1), etc.
    """
    return ((hour + 1) // 2) % 12


def get_hour_branch(hour: int) -> Branch:
    """Convert a 24-hour clock hour to the earthly branch."""
    idx = get_hour_branch_idx(hour)
    return Branch(idx + 1)


def compute_year_pillar(year: int, jd: float, cache: dict | None = None) -> StemBranch:
    """
    Compute the year pillar (年柱).
    The year pillar changes at 立春 (solar term), not January 1.
    Base: Year 4 AD = 甲子 (index 0 in stem/branch).
    """
    # Check if the date is before 立春 of this year
    if cache is not None:
        # Find 立春 JD for this year
        lichun_jd = None
        if year in cache:
            for term_name, iso_str in cache[year]:
                if term_name == "立春":
                    dt_term = datetime.fromisoformat(iso_str)
                    lichun_jd = gregorian_to_jd(dt_term.year, dt_term.month,
                                                dt_term.day, dt_term.hour, dt_term.minute)
                    break
        if lichun_jd is not None and jd < lichun_jd:
            year -= 1

    stem_idx = (year - 4) % 10
    branch_idx = (year - 4) % 12
    return StemBranch(Stem(stem_idx + 1), Branch(branch_idx + 1))


def compute_month_pillar(year_stem: Stem, jd: float, cache: dict | None = None) -> StemBranch:
    """
    Compute the month pillar (月柱).
    Month branch is determined by which 节 (jie) the date falls between.
    Month stem is computed from year stem using 五虎遁.
    """
    # Determine which 节 interval the date falls in
    # Get all 节 boundaries for the relevant period
    # The 12 month branches are determined by the 12 节:
    #   立春->寅月(0), 惊蛰->卯月(1), 清明->辰月(2),
    #   立夏->巳月(3), 芒种->午月(4), 小暑->未月(5),
    #   立秋->申月(6), 白露->酉月(7), 寒露->戌月(8),
    #   立冬->亥月(9), 大雪->子月(10), 小寒->丑月(11)
    jie_names = ["立春", "惊蛰", "清明", "立夏", "芒种", "小暑",
                 "立秋", "白露", "寒露", "立冬", "大雪", "小寒"]

    if cache is None:
        cache = load_solar_term_cache()
        if cache is None:
            precompute_solar_terms()
            cache = load_solar_term_cache()

    if cache is None:
        raise RuntimeError("Cannot load solar term cache")

    # Collect all 节 JD boundaries
    jie_boundaries: list[tuple[float, int]] = []  # (jd, month_branch_idx)
    for year in range(_jd_year_estimate(jd) - 1, _jd_year_estimate(jd) + 2):
        if year not in cache:
            continue
        for term_name, iso_str in cache[year]:
            if term_name in jie_names:
                dt_term = datetime.fromisoformat(iso_str)
                term_jd = gregorian_to_jd(dt_term.year, dt_term.month,
                                         dt_term.day, dt_term.hour, dt_term.minute)
                month_idx = jie_names.index(term_name)  # 0=寅月, 1=卯月, ...
                jie_boundaries.append((term_jd, month_idx))

    jie_boundaries.sort(key=lambda x: x[0])

    # Find which interval jd falls in
    month_branch_idx = 0  # default to 寅月
    for i, (t_jd, m_idx) in enumerate(jie_boundaries):
        if t_jd <= jd:
            month_branch_idx = m_idx
        else:
            break

    # 五虎遁: month_stem = (WU_HU_BASE[year_stem] - 1 + month_branch_idx) % 10
    base = WU_HU_BASE[year_stem]
    month_stem_idx = (base - 1 + month_branch_idx) % 10
    return StemBranch(Stem(month_stem_idx + 1), Branch(month_branch_idx + 1))


def _jd_year_estimate(jd: float) -> int:
    """Rough estimate of the year from a JD (within ~1 year)."""
    return int((jd - 1721119.0) / 365.2425 + 1)


# ═══════════════════════════════════════════════════════════════════════════════
# True Solar Time (真太阳时) correction
# ═══════════════════════════════════════════════════════════════════════════════
# Standard time zones use mean solar time at a standard meridian.
# True solar time corrects for: (1) longitude offset, (2) equation of time.

import math as _math


def _equation_of_time(day_of_year: int) -> float:
    """
    Approximate Equation of Time (in minutes) for a given day of year.
    Returns the difference: True Solar Time - Mean Solar Time.
    Accuracy ~±2 minutes.
    """
    B = (360.0 / 365.0) * (day_of_year - 81)
    B_rad = _math.radians(B)
    eot = 9.87 * _math.sin(2 * B_rad) - 7.53 * _math.cos(B_rad) - 1.5 * _math.sin(B_rad)
    return eot


def to_true_solar_time(dt: datetime, longitude: float, standard_meridian: float = 120.0) -> datetime:
    """
    Convert a standard datetime to true solar time.

    Args:
        dt: Local standard time datetime
        longitude: Observer's longitude in degrees (east positive)
        standard_meridian: Longitude of the standard time zone meridian (default 120 for UTC+8)

    Returns:
        Datetime adjusted to true solar time.

    Examples:
        Beijing (116.4°E, UTC+8 standard meridian 120°E):
          offset ≈ (116.4 - 120) * 4 = -14.4 minutes
          True solar noon is ~14 min after 12:00 standard time.

        Chengdu (104.0°E, UTC+8):
          offset ≈ (104 - 120) * 4 = -64 minutes
          True solar noon is ~64 min after 12:00 standard time.

        Urumqi (87.6°E, UTC+8):
          offset ≈ (87.6 - 120) * 4 ≈ -130 minutes
          True solar time is ~2 hours behind standard time.
    """
    from datetime import timedelta

    # 1. Longitude correction: 1 degree = 4 minutes
    longitude_offset = (longitude - standard_meridian) * 4.0

    # 2. Equation of time correction
    day_of_year = dt.timetuple().tm_yday
    eot = _equation_of_time(day_of_year)

    total_offset_minutes = longitude_offset + eot

    return dt + timedelta(minutes=total_offset_minutes)


# 常用中国城市经度参考
CITY_LONGITUDE: dict[str, float] = {
    "北京": 116.4, "上海": 121.5, "广州": 113.3, "深圳": 114.1,
    "成都": 104.1, "重庆": 106.5, "武汉": 114.3, "南京": 118.8,
    "杭州": 120.2, "西安": 108.9, "天津": 117.2, "沈阳": 123.4,
    "哈尔滨": 126.6, "昆明": 102.7, "乌鲁木齐": 87.6, "拉萨": 91.1,
    "郑州": 113.7, "济南": 117.0, "青岛": 120.4, "大连": 121.6,
    "厦门": 118.1, "福州": 119.3, "长沙": 113.0, "南昌": 115.9,
    "合肥": 117.3, "石家庄": 114.5, "太原": 112.5, "呼和浩特": 111.7,
    "南宁": 108.3, "贵阳": 106.7, "兰州": 103.8, "西宁": 101.8,
    "银川": 106.3, "海口": 110.3, "香港": 114.2, "澳门": 113.5,
    "台北": 121.5,
}


def compute_four_pillars(dt: datetime) -> tuple:
    """
    Compute full Four Pillars (四柱) from a datetime.
    Returns (FourPillars, current_solar_term_name, current_zhong_qi_name, month_general).
    """
    from .models import FourPillars
    from .constants import ZHONG_QI_TO_MONTH_GENERAL

    jd = gregorian_to_jd(dt.year, dt.month, dt.day, dt.hour, dt.minute)

    # Get solar terms
    cache = load_solar_term_cache()
    if cache is None:
        precompute_solar_terms()
        cache = load_solar_term_cache()

    jie_name, zhong_name = get_or_compute_solar_term(dt.year, dt.month, dt.day)

    # Month general
    month_general = ZHONG_QI_TO_MONTH_GENERAL[zhong_name]

    # Year pillar (adjusted for 立春)
    year_pillar = compute_year_pillar(dt.year, jd, cache)

    # Month pillar
    month_pillar = compute_month_pillar(year_pillar.stem, jd, cache)

    # Day pillar
    day_pillar = compute_day_pillar(jd)

    # Hour pillar
    hour_branch_idx = get_hour_branch_idx(dt.hour)
    hour_pillar = compute_hour_pillar(day_pillar.stem, hour_branch_idx)

    pillars = FourPillars(year=year_pillar, month=month_pillar, day=day_pillar, hour=hour_pillar)

    return pillars, jie_name, zhong_name, month_general
