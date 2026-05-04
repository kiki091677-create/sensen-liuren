"""
Data models for Da Liu Ren chart components. Pure dataclasses, no computation.
"""

from dataclasses import dataclass, field
from datetime import datetime
from .constants import Stem, Branch


@dataclass(frozen=True, slots=True)
class StemBranch:
    """A heavenly stem + earthly branch pair (e.g., 甲子)."""
    stem: Stem
    branch: Branch

    def __str__(self) -> str:
        from .constants import STEM_NAMES, BRANCH_NAMES
        return f"{STEM_NAMES[self.stem]}{BRANCH_NAMES[self.branch]}"

    @property
    def sexagenary_index(self) -> int:
        """0-59 index in the 六十甲子 cycle."""
        from .constants import JIA_ZI_INDEX
        return JIA_ZI_INDEX[(self.stem, self.branch)]


@dataclass(frozen=True, slots=True)
class FourPillars:
    """四柱 (year, month, day, hour)."""
    year: StemBranch
    month: StemBranch
    day: StemBranch
    hour: StemBranch


@dataclass(frozen=True, slots=True)
class FourLessons:
    """四课 (four lessons) — upper branches only."""
    gan_yang: Branch   # 干阳上神 (第一课)
    gan_yin: Branch    # 干阴上神 (第二课)
    zhi_yang: Branch   # 支阳上神 (第三课)
    zhi_yin: Branch    # 支阴上神 (第四课)


@dataclass(frozen=True, slots=True)
class ThreeTransmissions:
    """三传 (three transmissions) with school classification."""
    chu_chuan: Branch     # 初传
    zhong_chuan: Branch   # 中传
    mo_chuan: Branch      # 末传
    school_name: str      # e.g., "元首", "重审", "涉害", etc.
    sub_school: str | None = None  # e.g., "见机", "察微" for 涉害 variants


@dataclass
class PositionDetail:
    """Full detail for a single 地盘 position (1 of 12)."""
    earth_branch: Branch         # 地盘支
    heaven_branch: Branch        # 天盘神
    hidden_stem: Stem | None     # 遁干 (None if 空亡)
    tian_jiang: str              # 天将名
    liu_qin: str | None = None   # 六亲 (for 三传 and 四课 positions)
    shensha_tags: list[str] = field(default_factory=list)  # 神煞标记
    is_kong_wang: bool = False   # 是否空亡


@dataclass
class FullChart:
    """Complete Da Liu Ren divination chart."""
    input_datetime: datetime
    solar_term_name: str           # 当前节气名
    zhong_qi_name: str             # 当前中气名
    month_general: Branch          # 月将
    divination_hour: Branch        # 占时
    four_pillars: FourPillars
    heaven_plate: dict[Branch, Branch]  # 地盘 -> 天盘
    four_lessons: FourLessons
    three_transmissions: ThreeTransmissions
    nobleman_branch: Branch        # 贵人落处 (heaven branch)
    nobleman_earth: Branch         # 贵人地盘位置
    nobleman_direction: str        # "顺" or "逆"
    positions: list[PositionDetail]  # 12 positions in 子..亥 order
    kong_wang: tuple[Branch, Branch]  # 空亡二支
