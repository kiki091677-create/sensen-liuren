"""
Emptiness (空亡) — the two branches in the current 旬 that have no matching stem.
"""

from .models import StemBranch
from .hidden_stems import get_kong_wang_branches


def compute_kong_wang(day: StemBranch) -> tuple:
    """Return the two 空亡 branches."""
    return get_kong_wang_branches(day)
