"""
Heaven Plate (天盘) — rotated earth plate based on 月将 and 占时.
The 月将 is placed at the 占时 position on the 地盘.
"""

from .constants import Branch, BRANCH_ORDER


def compute_heaven_plate(month_general: Branch, divination_hour: Branch) -> tuple[dict[Branch, Branch], dict[Branch, Branch]]:
    """
    Compute the heaven plate (天盘).

    The 月将 is placed at the 占时 position, and all 12 branches rotate together.

    Returns:
        (earth_to_heaven, heaven_to_earth): two dicts mapping in both directions.
        earth_to_heaven[earth_branch] = heaven_branch_at_that_earth_position
        heaven_to_earth[heaven_branch] = earth_position_where_it_sits
    """
    mg_idx = month_general.value - 1  # 0-based
    dh_idx = divination_hour.value - 1  # 0-based

    earth_to_heaven: dict[Branch, Branch] = {}
    for i, earth_branch in enumerate(BRANCH_ORDER):
        heaven_idx = (mg_idx - dh_idx + i) % 12
        earth_to_heaven[earth_branch] = Branch(heaven_idx + 1)

    heaven_to_earth: dict[Branch, Branch] = {v: k for k, v in earth_to_heaven.items()}

    return earth_to_heaven, heaven_to_earth
