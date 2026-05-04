"""
Hidden Stems (遁干 / 旬遁) — assign heavenly stems to each earth branch
based on the 旬 (10-day block) the day falls in.
"""

from .constants import Stem, Branch, BRANCH_ORDER
from .models import StemBranch


def compute_hidden_stems(day: StemBranch) -> dict[Branch, Stem | None]:
    """
    Compute 遁干 for all 12 earth positions.

    The 旬 is determined by the sexagenary day.
    旬首 branch = branch that pairs with 甲 in this 旬.
    From 旬首, stems 甲..癸 are assigned in order.
    The two branches after 癸 have no stem (空亡 / None).

    Returns dict mapping earth_branch -> Stem or None.
    """
    stem_idx = day.stem.value - 1   # 0-based
    branch_idx = day.branch.value - 1  # 0-based

    # 旬首 branch index (0-based): the branch paired with 甲 in this 旬
    xun_start = (branch_idx - stem_idx) % 12

    hidden: dict[Branch, Stem | None] = {}
    for i in range(12):
        b = Branch((xun_start + i) % 12 + 1)
        if i < 10:
            hidden[b] = Stem(i + 1)
        else:
            hidden[b] = None  # 空亡

    return hidden


def get_kong_wang_branches(day: StemBranch) -> tuple[Branch, Branch]:
    """Return the two 空亡 branches for this day."""
    stem_idx = day.stem.value - 1
    branch_idx = day.branch.value - 1
    xun_start = (branch_idx - stem_idx) % 12
    k1 = Branch((xun_start + 10) % 12 + 1)
    k2 = Branch((xun_start + 11) % 12 + 1)
    return k1, k2
