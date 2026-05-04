"""
Six Relations (六亲) — based on five-element relationships between
the day stem and each transmission's hidden stem.
"""

from .constants import Stem, Branch, STEM_WUXING, WUXING_SHENG, WUXING_KE
from .models import ThreeTransmissions


def compute_six_relations(
    day_stem: Stem,
    three: ThreeTransmissions,
    hidden_stems: dict[Branch, Stem | None],
) -> dict[str, str | None]:
    """
    For each of the 三传, determine the 六亲 relationship.

    "我" = day stem's five-element.
    生我者 -> 父母, 我生者 -> 子孙
    克我者 -> 官鬼, 我克者 -> 妻财
    同我者 -> 兄弟

    Returns: {"初传": relation, "中传": relation, "末传": relation}
    """
    day_element = STEM_WUXING[day_stem]

    relations: dict[str, str | None] = {}
    for name, branch in [("初传", three.chu_chuan),
                          ("中传", three.zhong_chuan),
                          ("末传", three.mo_chuan)]:
        hidden = hidden_stems.get(branch)
        if hidden is None:
            relations[name] = None
            continue

        their_element = STEM_WUXING[hidden]

        if their_element == day_element:
            relations[name] = "兄弟"
        elif WUXING_SHENG[their_element] == day_element:  # 生我者
            relations[name] = "父母"
        elif WUXING_SHENG[day_element] == their_element:  # 我生者
            relations[name] = "子孙"
        elif WUXING_KE[their_element] == day_element:  # 克我者
            relations[name] = "官鬼"
        elif WUXING_KE[day_element] == their_element:  # 我克者
            relations[name] = "妻财"
        else:
            relations[name] = "—"

    return relations


def compute_lesson_liuqin(
    day_stem: Stem,
    lesson_upper: Branch,
    hidden_stems: dict[Branch, Stem | None],
) -> str | None:
    """Compute 六亲 for a single lesson's upper branch."""
    day_element = STEM_WUXING[day_stem]
    hidden = hidden_stems.get(lesson_upper)
    if hidden is None:
        return None
    their_element = STEM_WUXING[hidden]
    if their_element == day_element:
        return "兄弟"
    elif WUXING_SHENG[their_element] == day_element:
        return "父母"
    elif WUXING_SHENG[day_element] == their_element:
        return "子孙"
    elif WUXING_KE[their_element] == day_element:
        return "官鬼"
    elif WUXING_KE[day_element] == their_element:
        return "妻财"
    return "—"
