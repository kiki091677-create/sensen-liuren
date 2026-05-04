"""
Solar term computation using low-precision Meeus algorithm (Ch.25).
Computes the apparent geocentric ecliptic longitude of the Sun
and finds Jupiter times for all 24 solar terms via bisection.

Supports years 1900–2100. On first run, pre-computes all terms
and caches to JSON. Subsequent runs load from cache.
"""

import math
import json
import os
from datetime import datetime, timezone

_CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
_CACHE_FILE = os.path.join(_CACHE_DIR, "solar_terms_1900_2100.json")

# 24 solar terms in ecliptic longitude order
SOLAR_TERM_LONGS = [
    ("冬至", 270.0), ("小寒", 285.0), ("大寒", 300.0), ("立春", 315.0),
    ("雨水", 330.0), ("惊蛰", 345.0), ("春分", 0.0),   ("清明", 15.0),
    ("谷雨", 30.0),  ("立夏", 45.0),  ("小满", 60.0),  ("芒种", 75.0),
    ("夏至", 90.0),  ("小暑", 105.0), ("大暑", 120.0), ("立秋", 135.0),
    ("处暑", 150.0), ("白露", 165.0), ("秋分", 180.0), ("寒露", 195.0),
    ("霜降", 210.0), ("立冬", 225.0), ("小雪", 240.0), ("大雪", 255.0),
]


def _gregorian_to_jd(year: int, month: int, day: float) -> float:
    """Convert Gregorian calendar date to Julian Day Number (at 0h UT)."""
    a = (14 - month) // 12
    y = year + 4800 - a
    m = month + 12 * a - 3
    jdn = day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045
    return float(jdn)


def _jd_to_datetime(jd: float) -> datetime:
    """Convert Julian Day to datetime (UTC, approx)."""
    jd = jd + 0.5
    Z = int(jd)
    F = jd - Z
    if Z < 2299161:
        A = Z
    else:
        alpha = int((Z - 1867216.25) / 36524.25)
        A = Z + 1 + alpha - alpha // 4
    B = A + 1524
    C = int((B - 122.1) / 365.25)
    D = int(365.25 * C)
    E = int((B - D) / 30.6001)
    day = B - D - int(30.6001 * E) + F
    month = E - 1 if E < 14 else E - 13
    year = C - 4716 if month > 2 else C - 4715
    d = int(day)
    frac = day - d
    h = int(frac * 24)
    m = int((frac * 24 - h) * 60)
    s = int(((frac * 24 - h) * 60 - m) * 60)
    # Clamp to valid ranges
    h = min(h, 23)
    m = min(m, 59)
    s = min(s, 59)
    d = min(d, 28) if (month == 2 and (year % 4 != 0 or (year % 100 == 0 and year % 400 != 0))) else min(d, 30 if month in (4, 6, 9, 11) else 31)
    return datetime(year, month, d, h, m, s)


def sun_apparent_longitude(jd: float) -> float:
    """
    Compute the Sun's apparent geocentric ecliptic longitude in degrees [0, 360).
    Uses the Meeus Ch.25 low-precision method. Accuracy ~0.01 degrees.
    """
    T = (jd - 2451545.0) / 36525.0

    # Geometric mean longitude
    L0 = (280.46646 + 36000.76983 * T + 0.0003032 * T * T) % 360

    # Mean anomaly
    M = (357.52911 + 35999.05029 * T - 0.0001537 * T * T) % 360
    M_rad = math.radians(M)

    # Equation of center
    C = ((1.914602 - 0.004817 * T - 0.000014 * T * T) * math.sin(M_rad)
         + (0.019993 - 0.000101 * T) * math.sin(2 * M_rad)
         + 0.000289 * math.sin(3 * M_rad))

    # True longitude
    true_lon = (L0 + C) % 360

    # Nutation correction
    Omega = (125.04 - 1934.136 * T) % 360
    apparent_lon = true_lon - 0.00569 - 0.00478 * math.sin(math.radians(Omega))

    return apparent_lon % 360


def _bisect_solar_term(target_lon: float, jd_start: float) -> float:
    """
    Find the JD when the Sun's apparent longitude crosses `target_lon`.
    Searches forward from jd_start using bisection.
    """
    jd_low = jd_start
    jd_high = jd_start + 30.0  # solar terms are at most ~30 days apart

    # Make sure the target is actually crossed in this interval
    lon_low = sun_apparent_longitude(jd_low)
    # Normalize longitude difference
    diff = (target_lon - lon_low) % 360
    if diff > 180:
        diff -= 360

    # The longitude should be monotonically increasing (~1 deg/day)
    # So we need low < target < high (mod 360)
    for _ in range(100):
        lon_high = sun_apparent_longitude(jd_high)
        if _has_crossed(lon_low, lon_high, target_lon):
            break
        jd_high += 5.0

    # Bisection
    for _ in range(50):
        jd_mid = (jd_low + jd_high) / 2.0
        lon_mid = sun_apparent_longitude(jd_mid)
        if _has_crossed(lon_low, lon_mid, target_lon):
            jd_high = jd_mid
        else:
            jd_low = jd_mid
            lon_low = lon_mid

        if jd_high - jd_low < 1e-6:  # ~0.09 seconds
            break

    return (jd_low + jd_high) / 2.0


def _has_crossed(lon_a: float, lon_b: float, target: float) -> bool:
    """
    Check if longitude has crossed `target` going from lon_a to lon_b.
    All values in degrees [0, 360).
    """
    # Normalize all to be >= target
    a = (lon_a - target) % 360
    b = (lon_b - target) % 360
    # If a is close to 360 and b is small, we crossed the target
    return a > 300 and b < 60 and b < a


def compute_solar_terms_for_year(year: int) -> list[tuple[str, float]]:
    """
    Compute all 24 solar terms for a given year.
    Returns list of (term_name, jd).
    Starts searching from Dec 15 of the previous year.
    """
    # Start from Dec 15 of previous year (before 冬至)
    jd_start = _gregorian_to_jd(year - 1, 12, 15.0)

    results: list[tuple[str, float]] = []
    for term_name, target_lon in SOLAR_TERM_LONGS:
        jd = _bisect_solar_term(target_lon, jd_start)
        results.append((term_name, jd))
        jd_start = jd - 1.0  # start just before this term for next search

    return results


def precompute_solar_terms(start_year: int = 1900, end_year: int = 2100) -> dict[int, list[tuple[str, str]]]:
    """
    Pre-compute all solar terms for a range of years.
    Returns {year: [(term_name, iso_datetime_str), ...]}.
    """
    os.makedirs(_CACHE_DIR, exist_ok=True)
    all_terms: dict[int, list[tuple[str, str]]] = {}

    current_jd = _gregorian_to_jd(start_year - 1, 12, 15.0)

    for year in range(start_year, end_year + 1):
        year_terms: list[tuple[str, str]] = []
        for term_name, target_lon in SOLAR_TERM_LONGS:
            jd = _bisect_solar_term(target_lon, current_jd)
            dt = _jd_to_datetime(jd)
            year_terms.append((term_name, dt.isoformat()))
            current_jd = jd - 1.0
        all_terms[year] = year_terms

    with open(_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(all_terms, f, ensure_ascii=False)

    return all_terms


def load_solar_term_cache() -> dict[int, list[tuple[str, str]]] | None:
    """Load pre-computed solar terms from cache, or return None."""
    if not os.path.exists(_CACHE_FILE):
        return None
    try:
        with open(_CACHE_FILE, "r", encoding="utf-8") as f:
            return {int(k): v for k, v in json.load(f).items()}
    except (json.JSONDecodeError, KeyError):
        return None


def get_or_compute_solar_term(year: int, month: int, day: float, force_recompute: bool = False) -> tuple[str, str]:
    """
    Determine the solar term and mid-energy (中气) for a given date.

    Returns:
        (current_节_name, current_中气_name)
    """
    if force_recompute or not os.path.exists(_CACHE_FILE):
        precompute_solar_terms()

    cache = load_solar_term_cache()
    if cache is None:
        precompute_solar_terms()
        cache = load_solar_term_cache()

    if cache is None:
        raise RuntimeError("Failed to compute or load solar term cache")

    # Build a list of all term boundaries for the relevant years
    jd = _gregorian_to_jd(year, month, day)
    jd_start = _gregorian_to_jd(year - 1, 12, 15.0)

    # Compute terms spanning the needed years
    term_boundaries: list[tuple[float, str]] = []
    for y in (year - 1, year, year + 1):
        if y in cache:
            for term_name, iso_str in cache[y]:
                dt_term = datetime.fromisoformat(iso_str)
                term_jd = _gregorian_to_jd(dt_term.year, dt_term.month,
                                           dt_term.day + dt_term.hour / 24.0
                                           + dt_term.minute / 1440.0
                                           + dt_term.second / 86400.0)
                term_boundaries.append((term_jd, term_name))

    term_boundaries.sort(key=lambda x: x[0])

    # Find which interval jd falls in
    current_jie = "冬至"
    current_zhong = "冬至"

    for i, (t_jd, t_name) in enumerate(term_boundaries):
        if t_jd > jd:
            break
        # Determine if this term is 节 or 中
        if t_name in ("冬至", "大寒", "雨水", "春分", "谷雨", "小满",
                       "夏至", "大暑", "处暑", "秋分", "霜降", "小雪"):
            current_zhong = t_name
        else:
            current_jie = t_name

    return current_jie, current_zhong
