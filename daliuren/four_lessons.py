"""
Four Lessons (四课) derivation from day stem/branch and heaven plate.
"""

from .constants import Stem, Branch, STEM_LODGE
from .models import FourLessons


def compute_four_lessons(day_stem: Stem, day_branch: Branch,
                         earth_to_heaven: dict[Branch, Branch]) -> FourLessons:
    """
    Compute the Four Lessons.

    Lesson 1 (干阳/第一课): heaven branch above the lodge of day stem.
    Lesson 2 (干阴/第二课): heaven branch above Lesson 1's branch on earth.
    Lesson 3 (支阳/第三课): heaven branch above the day branch.
    Lesson 4 (支阴/第四课): heaven branch above Lesson 3's branch on earth.
    """
    lodge = STEM_LODGE[day_stem]       # where day stem resides on earth plate
    gan_yang = earth_to_heaven[lodge]  # 第一课
    gan_yin = earth_to_heaven[gan_yang]  # 第二课
    zhi_yang = earth_to_heaven[day_branch]  # 第三课
    zhi_yin = earth_to_heaven[zhi_yang]      # 第四课

    return FourLessons(gan_yang=gan_yang, gan_yin=gan_yin,
                       zhi_yang=zhi_yang, zhi_yin=zhi_yin)
