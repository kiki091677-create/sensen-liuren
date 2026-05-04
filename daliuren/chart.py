"""
Main chart orchestrator: assembles a complete Da Liu Ren chart from a datetime.
"""

from datetime import datetime

from .constants import (
    Stem, Branch, BRANCH_ORDER, STEM_NAMES, BRANCH_NAMES,
    MONTH_GENERAL_NAMES, ZHONG_QI_TO_MONTH_GENERAL,
)
from .models import (
    StemBranch, FourPillars, FourLessons, ThreeTransmissions,
    PositionDetail, FullChart,
)
from .calendar_utils import (
    gregorian_to_jd, get_hour_branch, compute_four_pillars,
)
from .solar_terms import get_or_compute_solar_term
from .heaven_plate import compute_heaven_plate
from .four_lessons import compute_four_lessons
from .three_transmissions import compute_three_transmissions
from .nobleman import compute_nobleman_and_generals
from .hidden_stems import compute_hidden_stems, get_kong_wang_branches
from .six_relations import compute_six_relations, compute_lesson_liuqin
from .shensha import SHENSHA_REGISTRY, ShenshaContext


def calculate_chart(dt: datetime, flexible_hour: int | None = None,
                   use_true_solar: bool = False, longitude: float = 120.0) -> FullChart:
    """
    Main pipeline: Gregorian datetime -> complete Da Liu Ren chart.

    Args:
        dt: The datetime to calculate for
        flexible_hour: If provided, shifts the hour by this many minutes for 活时.
                       A small offset (-30 to +30) changes the 时辰 within the same day.
        use_true_solar: If True, apply true solar time correction using longitude.
        longitude: Observer's east longitude in degrees (used with use_true_solar).
    """

    from datetime import timedelta

    # Apply true solar time correction if requested
    if use_true_solar:
        from .calendar_utils import to_true_solar_time
        dt = to_true_solar_time(dt, longitude)

    # Apply flexible hour (活时) adjustment
    if flexible_hour is not None and flexible_hour != 0:
        dt = dt + timedelta(minutes=flexible_hour)

    # 1. Four Pillars, solar term, month general
    pillars, jie_name, zhong_name, month_general = compute_four_pillars(dt)

    # 2. Divination hour
    divination_hour = get_hour_branch(dt.hour)

    # 3. Heaven plate
    earth_to_heaven, heaven_to_earth = compute_heaven_plate(month_general, divination_hour)

    # 4. Four lessons
    lessons = compute_four_lessons(pillars.day.stem, pillars.day.branch, earth_to_heaven)

    # 5. Three transmissions
    transmissions = compute_three_transmissions(
        pillars.day.stem, pillars.day.branch,
        lessons, earth_to_heaven, heaven_to_earth,
        month_general, divination_hour,
    )

    # 6. Nobleman and heavenly generals
    nobleman, nobleman_earth, direction, generals = compute_nobleman_and_generals(
        pillars.day.stem, divination_hour, heaven_to_earth,
    )

    # 7. Hidden stems
    hidden_stems = compute_hidden_stems(pillars.day)

    # 8. Six relations
    six_rels = compute_six_relations(pillars.day.stem, transmissions, hidden_stems)

    # 9. Kong wang
    kong_wang = get_kong_wang_branches(pillars.day)

    # 10. Shensha
    ctx = ShenshaContext(
        year=pillars.year, month=pillars.month, day=pillars.day, hour=pillars.hour,
    )
    all_shensha = SHENSHA_REGISTRY.compute_all(ctx)

    # 11. Build position details
    positions: list[PositionDetail] = []
    for earth_branch in BRANCH_ORDER:
        heaven = earth_to_heaven[earth_branch]
        h_stem = hidden_stems.get(earth_branch)
        pos = PositionDetail(
            earth_branch=earth_branch,
            heaven_branch=heaven,
            hidden_stem=h_stem,
            tian_jiang=generals.get(earth_branch, ""),
            is_kong_wang=(earth_branch in kong_wang),
        )
        # Collect shensha for this position
        tags: list[str] = []
        for name, branches in all_shensha.items():
            if earth_branch in branches:
                tags.append(name)
        pos.shensha_tags = tags
        positions.append(pos)

    # 12. Assemble
    chart = FullChart(
        input_datetime=dt,
        solar_term_name=jie_name,
        zhong_qi_name=zhong_name,
        month_general=month_general,
        divination_hour=divination_hour,
        four_pillars=pillars,
        heaven_plate=earth_to_heaven,
        four_lessons=lessons,
        three_transmissions=transmissions,
        nobleman_branch=nobleman,
        nobleman_earth=nobleman_earth,
        nobleman_direction=direction,
        positions=positions,
        kong_wang=kong_wang,
    )

    return chart
