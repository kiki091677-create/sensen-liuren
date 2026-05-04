"""
Nobleman (贵人) and Twelve Heavenly Generals (十二天将) distribution.
"""

from .constants import (
    Stem, Branch, BRANCH_ORDER,
    NOBLEMAN_TABLE, DAY_HOURS, SHUN_DI,
    GENERAL_NAMES,
)


def compute_nobleman_and_generals(
    day_stem: Stem,
    divination_hour: Branch,
    heaven_to_earth: dict[Branch, Branch],
) -> tuple[Branch, Branch, str, dict[Branch, str]]:
    """
    Determine the 贵人, then distribute all 12 天将.

    Returns:
        (nobleman_branch, nobleman_earth, direction_str, {earth_branch: general_name})
    """
    # Step 1: Day or night?
    if divination_hour in DAY_HOURS:
        nobleman = NOBLEMAN_TABLE[day_stem][0]  # 昼贵
    else:
        nobleman = NOBLEMAN_TABLE[day_stem][1]  # 夜贵

    # Step 2: Find where nobleman sits on earth plate
    nobleman_earth = heaven_to_earth[nobleman]

    # Step 3: Determine direction (顺/逆)
    if nobleman_earth in SHUN_DI:
        direction = 1   # clockwise on heaven plate
        dir_str = "顺"
    else:
        direction = -1  # counter-clockwise
        dir_str = "逆"

    # Step 4: Distribute 12 generals along heaven plate
    generals: dict[Branch, str] = {}
    current_heaven = nobleman

    for i, name in enumerate(GENERAL_NAMES):
        # Find earth position of this heaven branch
        current_earth = heaven_to_earth[current_heaven]
        generals[current_earth] = name

        # Move to next position on heaven plate based on direction
        next_idx = (current_heaven.value - 1 + direction) % 12
        current_heaven = Branch(next_idx + 1)

    return nobleman, nobleman_earth, dir_str, generals
