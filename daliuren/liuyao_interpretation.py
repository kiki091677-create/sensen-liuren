"""
六爻 (Liu Yao) — Detailed interpretation engine.

Produces nuanced, specific readings with timing predictions (应期).
Avoids vague/generic statements. Incorporates:
- 卦象/卦辞 analysis
- 动爻 detailed implications
- 用神 strength and position analysis
- 世应 relationship
- 六兽 influence
- 月建/日建 effects
- 旬空 (Xun Kong) computation
- Specific 应期 timing
- 互卦 influence
"""

from dataclasses import dataclass
from typing import Optional

from .liuyao import LiuYaoChart, YaoLine, get_yongshen, compute_yongshen_analysis
from .liuyao_data import (
    HEXAGRAMS, HexagramData,
    TRIGRAM_NAMES, TRIGRAM_SYMBOL, TRIGRAM_WUXING, TRIGRAM_NATURE,
    WUXING_SHENG, WUXING_KE,
    BRANCH_WUXING_MAP, STEM_WUXING_MAP, BRANCH_ORDER_LIST,
    LIUSHEN_MEANING,
    CHANG_SHENG_ORDER, get_chang_sheng,
    get_chong_branch, get_liuhe_branch, get_sanhe_branches,
    YONGSHEN_MAP,
)


@dataclass
class LiuYaoInterpretation:
    gua_overview: str          # 卦象总览
    gua_ci_analysis: str       # 卦辞解读
    dongyao_analysis: str      # 动爻详解
    yongshen_analysis: str     # 用神分析
    shiying_analysis: str      # 世应分析
    liushen_analysis: str      # 六兽/六神分析
    yingqi_prediction: str     # 应期预测（具体）
    action_advice: str         # 行动建议


def interpret(chart: LiuYaoChart, question_type: str = "综合",
              question_detail: str = "") -> LiuYaoInterpretation:
    """Main interpretation entry point."""

    gua_overview = _analyze_gua_overview(chart, question_type)
    gua_ci = _analyze_gua_ci(chart, question_type)
    dongyao = _analyze_dongyao(chart, question_type)
    yongshen = _analyze_yongshen(chart, question_type)
    shiying = _analyze_shiying(chart, question_type)
    liushen = _analyze_liushen(chart)
    yingqi = _predict_yingqi(chart, question_type, question_detail)
    advice = _action_advice(chart, question_type, question_detail)

    return LiuYaoInterpretation(
        gua_overview=gua_overview,
        gua_ci_analysis=gua_ci,
        dongyao_analysis=dongyao,
        yongshen_analysis=yongshen,
        shiying_analysis=shiying,
        liushen_analysis=liushen,
        yingqi_prediction=yingqi,
        action_advice=advice,
    )


# ═══════════════════════════════════════════════════════════════════════════════
# Section 1: 卦象总览 (Hexagram Overview)
# ═══════════════════════════════════════════════════════════════════════════════

def _analyze_gua_overview(chart: LiuYaoChart, question_type: str) -> str:
    """Overall hexagram analysis with detailed trigram interaction analysis."""
    original = chart.original_gua
    lower = original.lower_trigram
    upper = original.upper_trigram

    lines = []
    lines.append(f"╔══════════════════════════════════════╗")
    lines.append(f"║     🪷 六 爻 卦 象 总 览 🪷       ║")
    lines.append(f"╚══════════════════════════════════════╝")
    lines.append("")

    # Basic identification
    lines.append(f"【本卦】{TRIGRAM_SYMBOL[upper]}{TRIGRAM_SYMBOL[lower]} {original.name}")
    lines.append(f"  上卦：{TRIGRAM_NAMES[upper]}{TRIGRAM_SYMBOL[upper]}（{TRIGRAM_WUXING[upper]}，{TRIGRAM_NATURE[upper]}，{_describe_trigram_character(upper)}）")
    lines.append(f"  下卦：{TRIGRAM_NAMES[lower]}{TRIGRAM_SYMBOL[lower]}（{TRIGRAM_WUXING[lower]}，{TRIGRAM_NATURE[lower]}，{_describe_trigram_character(lower)}）")
    lines.append(f"  卦宫：{original.palace_name}宫（属{original.palace_wuxing}）")
    lines.append(f"  世爻：第{original.shi}爻　　应爻：第{original.ying}爻")
    lines.append("")

    # 变卦
    if chart.changed_gua:
        cg = chart.changed_gua
        lines.append(f"【变卦】{TRIGRAM_SYMBOL[cg.upper_trigram]}{TRIGRAM_SYMBOL[cg.lower_trigram]} {cg.name}")
        lines.append(f"  上卦：{TRIGRAM_NAMES[cg.upper_trigram]}（{TRIGRAM_WUXING[cg.upper_trigram]}）")
        lines.append(f"  下卦：{TRIGRAM_NAMES[cg.lower_trigram]}（{TRIGRAM_WUXING[cg.lower_trigram]}）")
        lines.append(f"  动爻：第{'、'.join(str(p) for p in chart.changing_lines)}爻发动")
        lines.append("")

    # 互卦
    lines.append(f"【互卦】{chart.mutual_gua_name}")
    lines.append(f"  {chart.mutual_gua_desc}")
    lines.append("")

    # Trigram interaction analysis
    lines.append("【上下卦关系】")
    upper_wx = TRIGRAM_WUXING[upper]
    lower_wx = TRIGRAM_WUXING[lower]
    lines.append(_describe_trigram_interaction(lower, upper, lower_wx, upper_wx))

    # 体用生克 (梅易视角)
    lines.append("")
    lines.append("【体用生克】")
    lines.append(_describe_tiyong(lower, upper, lower_wx, upper_wx, chart, question_type))

    return "\n".join(lines)


def _describe_trigram_character(trigram: int) -> str:
    chars = {0: "柔顺包容，厚德载物", 1: "静止稳重，适可而止",
             2: "险陷流动，以柔克刚", 3: "入微渗透，柔顺灵活",
             4: "震动奋发，积极进取", 5: "光明附丽，文明智慧",
             6: "喜悦沟通，和悦相处", 7: "刚健不息，创始引领"}
    return chars.get(trigram, "")


def _describe_trigram_interaction(lower: int, upper: int, lw: str, uw: str) -> str:
    """Describe how the upper and lower trigrams interact."""
    parts = []

    if WUXING_SHENG.get(lw) == uw:
        parts.append(f"下卦{TRIGRAM_NAMES[lower]}（{lw}）生上卦{TRIGRAM_NAMES[upper]}（{uw}）：内在动力支持外在表现。自身实力在滋养事情的发展，但可能消耗过大。事情根基稳，向上有推动力。")
    elif WUXING_SHENG.get(uw) == lw:
        parts.append(f"上卦{TRIGRAM_NAMES[upper]}（{uw}）生下卦{TRIGRAM_NAMES[lower]}（{lw}）：外部环境滋养内在根基。事情的发展反过来增强自身实力，有贵人相助之象。局势有利。")
    elif WUXING_KE.get(lw) == uw:
        parts.append(f"下卦{TRIGRAM_NAMES[lower]}（{lw}）克上卦{TRIGRAM_NAMES[upper]}（{uw}）：内在有力量掌控外在局面。自身占据主动，能够驾驭事态。但须防过度自信导致对抗。")
    elif WUXING_KE.get(uw) == lw:
        parts.append(f"上卦{TRIGRAM_NAMES[upper]}（{uw}）克下卦{TRIGRAM_NAMES[lower]}（{lw}）：外部环境压制内在根基。事情发展遇到外部阻力，自身受制于外界。宜以柔克刚，不宜硬碰。")
    else:
        parts.append(f"上下卦五行同属{lw}：内外一致，表里如一。自身与事情处于同一频率，发展平稳。但缺乏变化和突破的动力。")

    # 卦象特殊组合
    if lower == 0 and upper == 7:  # 地天泰
        parts.append("此为「地天泰」之象，天地交泰、阴阳和合，上下沟通顺畅，万事通达之征。阳气上升、阴气下降，交互成泰。")
    elif lower == 7 and upper == 0:  # 天地否
        parts.append("此为「天地否」之象，天地不交、闭塞不通。阳气在上不降、阴气在下不升，两不相交，事情多有阻碍。")
    elif lower == 2 and upper == 5:  # 火水未济
        parts.append("火在水上，不得其位，事尚未成。但火炎上、水润下，终有相交之时。目前时机未到。")
    elif lower == 5 and upper == 2:  # 水火既济
        parts.append("水在火上，各得其位，事已有成。但既济之后便是未济之始，须防盛极而衰。")

    return "\n".join(parts)


def _describe_tiyong(lower: int, upper: int, lw: str, uw: str,
                     chart: LiuYaoChart, question_type: str) -> str:
    """体用生克 analysis (from 梅花易数 perspective, adapted for 六爻)."""
    # 体卦 = 下卦 (代表自己), 用卦 = 上卦 (代表事情)
    lines = []
    lines.append(f"体卦（己身）：{TRIGRAM_NAMES[lower]}{TRIGRAM_SYMBOL[lower]} 属{lw} — 代表占问者的自身状态和内在根基。")
    lines.append(f"用卦（所问）：{TRIGRAM_NAMES[upper]}{TRIGRAM_SYMBOL[upper]} 属{uw} — 代表所问之事的外在环境和条件。")

    if WUXING_SHENG.get(lw) == uw:
        lines.append(f"体生用（{lw}→{uw}）：自身能量流向事情，你需要为此付出较多精力、时间或资源。事情可成，但有损耗。适合长期投入的事业和感情。")
    elif WUXING_SHENG.get(uw) == lw:
        lines.append(f"用生体（{uw}→{lw}）：事情反向滋养自身，大吉之象。不需太多付出便有收获，有贵人暗助之感。投资、合作之事尤其有利。")
    elif WUXING_KE.get(lw) == uw:
        lines.append(f"体克用（{lw}克{uw}）：你能掌控事情的走向，主动权在握。适合主动出击、竞争、谈判。但须防止用力过猛。")
    elif WUXING_KE.get(uw) == lw:
        lines.append(f"用克体（{uw}克{lw}）：事情对自身形成压力甚至伤害。当前环境对你不利，须谨慎行事、韬光养晦。不宜冒险或扩张。")
    else:
        lines.append(f"体用比和（同为{lw}）：自身与事情和谐一致，发展平稳顺利。大吉之象。所求之事顺其自然即可达成。")

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════════════
# Section 2: 卦辞解读 (Gua Ci Analysis)
# ═══════════════════════════════════════════════════════════════════════════════

def _analyze_gua_ci(chart: LiuYaoChart, question_type: str) -> str:
    """Interpret the hexagram's oracle text in context of the question."""
    original = chart.original_gua

    lines = []
    lines.append(f"【{original.name}·卦辞】")
    lines.append(f"原文要义：{original.gua_ci}")
    lines.append("")

    # Contextualize to question type
    lines.append(_contextualize_gua_ci(original, question_type, chart))

    if chart.changed_gua:
        cg = chart.changed_gua
        lines.append("")
        lines.append(f"【变卦·{cg.name}·卦辞】")
        lines.append(f"原文要义：{cg.gua_ci}")
        lines.append("")
        lines.append(f"→ 变卦指示事情的最终走向。由「{original.name}」变为「{cg.name}」，")
        lines.append(f"  暗示事情的性质或状态将发生如下转变：")
        lines.append(f"  {_describe_gua_transition(original, cg)}")

    return "\n".join(lines)


def _contextualize_gua_ci(gua: HexagramData, question_type: str,
                           chart: LiuYaoChart) -> str:
    """Provide question-type-specific interpretation of the gua ci."""
    name = gua.name
    pal_wx = gua.palace_wuxing

    context = []

    if question_type in ("事业", "官运", "工作", "升职"):
        context.append(f"以{question_type}之事来观此卦：")
        if name in ("乾为天", "火天大有", "雷天大壮", "地天泰", "泽天夬"):
            context.append("→ 阳刚当位，事业有上升空间。宜主动出击、把握时机。高层或长辈可能是助力。")
        elif name in ("坤为地", "地山谦", "地泽临"):
            context.append("→ 柔顺守成，宜稳扎稳打。不急不躁，以德服人方能长久。")
        elif name in ("水雷屯", "山水蒙", "泽水困", "水山蹇"):
            context.append("→ 事业正处艰难期，不可急于求成。屯蒙之卦暗示需要学习和积蓄力量。")
        elif name in ("风火家人", "泽雷随"):
            context.append("→ 宜注意团队协作和人际关系，独木难支。跟随有经验的人可以加速发展。")
        else:
            context.append(f"→ 结合卦象，你的事业运势需要关注「{pal_wx}」属性的能量。"
                          f"当前须审视自身定位，找准发力点后再行动。")

    elif question_type in ("财运", "生意", "求财", "投资"):
        context.append(f"以{question_type}之事来观此卦：")
        if name in ("火天大有", "风雷益", "地天泰", "水天需", "山天大畜"):
            context.append("→ 大有、益、泰皆为利财之卦。财运有上升之势，但需（大畜）有耐心地积蓄。")
        elif name in ("山地剥", "天地否", "水山蹇"):
            context.append("→ 剥、否、蹇之卦不利求财，宜保守理财，避免大额投资。")
        elif name in ("泽火革", "火风鼎"):
            context.append("→ 变革和创新是财运增长的关键。旧的盈利模式需要调整。")
        else:
            context.append(f"→ 财运与卦中「妻财」爻的旺衰密切相关。详见用神分析部分。")

    elif question_type in ("感情", "婚姻", "恋爱"):
        context.append(f"以{question_type}之事来观此卦：")
        if name in ("泽山咸", "雷泽归妹", "风火家人", "地天泰", "泽雷随"):
            context.append("→ 咸为感应、归妹为婚嫁，皆为感情婚姻之上卦。感情发展顺遂。")
        elif name in ("火泽睽", "天风姤", "山水蒙"):
            context.append("→ 睽为乖离、姤为偶遇而不正，感情中可能有误解或第三方因素。宜坦诚沟通。")
        elif name in ("天地否", "泽水困"):
            context.append("→ 感情目前处于低谷或困境，否极泰来需要时间和双方的共同努力。")
        else:
            context.append(f"→ 感情之事需看世应关系和「妻财/官鬼」爻。详见下文分析。")

    elif question_type in ("健康", "疾病"):
        context.append(f"以{question_type}之事来观此卦：")
        if name in ("山雷颐", "地雷复", "水雷屯"):
            context.append("→ 颐为颐养、复为恢复。身体康复有望，但需静养调理，不可急于求成。")
        elif name in ("火雷噬嗑", "泽水困", "山地剥"):
            context.append("→ 当前身体状况可能遇到阻碍，需要寻求专业医疗帮助，不可讳疾忌医。")
        else:
            context.append("→ 健康之事需看「子孙」爻（医药星）的旺衰，见下文用神分析。")

    elif question_type in ("考试", "学业"):
        context.append(f"以{question_type}之事来观此卦：")
        if name in ("山水蒙", "火风鼎", "风雷益", "天火同人"):
            context.append("→ 蒙为启蒙、学习之象。益为增进。学业有上升空间，但需勤奋。")
        elif name in ("水雷屯", "泽水困"):
            context.append("→ 学习可能遇到瓶颈，困卦提示需要找到正确的学习方法。")
        else:
            context.append("→ 考试学业看「父母」爻（文书星），见下文用神分析。")

    elif question_type in ("出行", "远行"):
        context.append(f"以{question_type}之事来观此卦：")
        if name in ("火山旅", "雷水解", "风雷益"):
            context.append("→ 旅为行旅之卦。解为解除阻碍。出行之事可行。")
        elif name in ("水山蹇", "天地否"):
            context.append("→ 蹇为艰难、否为不通。出行可能遇到阻碍，建议改期或做好充分准备。")
        else:
            context.append(f"→ 出行之事需看「驿马」等神煞是否出现，结合动爻判断出行时机。")

    elif question_type in ("合作", "竞争"):
        context.append(f"以{question_type}之事来观此卦：")
        if name in ("天火同人", "泽地萃", "地天泰", "泽山咸"):
            context.append("→ 同人、萃、泰皆利于合作。合作之事有望成功。")
        elif name in ("天水讼", "火泽睽", "泽天夬"):
            context.append("→ 讼为争论、睽为分歧。合作中可能出现矛盾和分歧，需要契约精神。")
        else:
            context.append("→ 合作看世应关系、竞争看「兄弟」爻的旺衰，详见下文。")

    elif question_type in ("子女", "生育"):
        context.append(f"以{question_type}之事来观此卦：")
        if name in ("山雷颐", "风雷益", "雷地豫", "地雷复"):
            context.append("→ 颐为养育、益为增益。生育养育之事较为顺利。")
        else:
            context.append("→ 子女生育看「子孙」爻的旺衰，见下文用神分析。")

    else:  # 综合
        context.append("综合来看此卦：")
        if gua.number in (1, 2, 11, 14, 15, 24, 42, 50, 58, 63):
            context.append("→ 此为吉卦，整体运势向好。所问之事有较大成功可能。")
        elif gua.number in (12, 23, 29, 36, 39, 44, 47, 54):
            context.append("→ 此卦有较多警示，须谨慎行事。但不是绝对不可为，关键在于如何应对。")
        else:
            context.append("→ 此卦吉凶参半，具体须看动爻和用神的配置。静观其变、顺势而为为上策。")

    return "\n".join(context)


def _describe_gua_transition(original: HexagramData, changed: HexagramData) -> str:
    """Describe the meaning of the transition from original to changed hexagram."""
    orig_name = original.name
    chg_name = changed.name

    transitions = {
        ("乾为天", "天风姤"): "从纯阳之体变为一阴初生，暗示事情由纯粹的主动进取转为需要警惕初现的衰退或意外因素。",
        ("乾为天", "天山遁"): "从进取转为退避，暗示当前不宜冒进，宜暂时退守、保全实力。",
        ("乾为天", "天地否"): "从天地交泰转为闭塞不通，事情由顺转逆，需要更加谨慎。",
        ("坤为地", "地雷复"): "从纯阴之体变为一阳来复，暗示事情在低谷后迎来新的生机和转机。",
        ("坤为地", "地泽临"): "从被动守成转为主动面对，事情即将从暗转明。",
        ("坤为地", "地天泰"): "从纯阴守成转为阴阳交泰，事情由闭塞转为通达，大吉之兆。",
    }

    key = (orig_name, chg_name)
    if key in transitions:
        return transitions[key]

    # Generic transition description
    orig_pal = original.palace_wuxing
    chg_pal = changed.palace_wuxing

    result = f"本卦属{TRIGRAM_NAMES[original.palace]}宫（{orig_pal}），"
    result += f"变卦属{TRIGRAM_NAMES[changed.palace]}宫（{chg_pal}）。"

    if WUXING_SHENG.get(orig_pal) == chg_pal:
        result += f"由{orig_pal}生{chg_pal}，事情的演变在消耗本体的能量，宜有条理地推进。"
    elif WUXING_SHENG.get(chg_pal) == orig_pal:
        result += f"由{chg_pal}生{orig_pal}，外部新生力量反过来滋养本体，是向好的转变。"
    elif WUXING_KE.get(orig_pal) == chg_pal:
        result += f"由{orig_pal}克{chg_pal}，本体在掌控事件的走向，主动性强。"
    elif WUXING_KE.get(chg_pal) == orig_pal:
        result += f"由{chg_pal}克{orig_pal}，事情发展可能超出掌控，须关注变化带来的压力。"
    else:
        result += f"五行同属{orig_pal}，稳中有变但本质未改。事情在原有轨道上发展。"

    return result


# ═══════════════════════════════════════════════════════════════════════════════
# Section 3: 动爻详解 (Changing Lines Analysis)
# ═══════════════════════════════════════════════════════════════════════════════

def _analyze_dongyao(chart: LiuYaoChart, question_type: str) -> str:
    """Detailed analysis of each changing line."""
    lines = []

    if not chart.changing_lines:
        lines.append("本卦无动爻（静卦）。")
        lines.append("")
        lines.append("静卦之义：事情处于相对静止状态，短期内不会有太大变化。")
        lines.append("这并不意味着无事发生，而是事情以缓慢、稳定的方式在进行。")
        lines.append("静卦之下，自身的主动性和选择权显得尤为重要 —— 卦不动，人须动。")
        lines.append("建议：不要被动等待外部变化，而应从自身出发寻找突破口。")
        return "\n".join(lines)

    lines.append(f"本卦有{len(chart.changing_lines)}个动爻：第{'、'.join(str(p) for p in chart.changing_lines)}爻发动。")
    lines.append("")

    for pos in chart.changing_lines:
        line = chart.original_lines[pos - 1]  # 0-indexed
        lines.append(f"{'─' * 48}")
        lines.append(f"▸ 第{pos}爻（{line.position_name}）发动：{line.yao_label}")
        lines.append(f"  纳甲：{line.gan}{line.zhi}（{line.line_wuxing}）  |  六亲：{line.liuqin}  |  六神：{line.liushen}")
        lines.append(f"  十二长生：{line.chang_sheng}  |  {'世爻' if line.shi_ying == '世' else '应爻' if line.shi_ying == '应' else ''}")
        lines.append("")

        # Yao ci
        if line.yao_ci:
            lines.append(f"  爻辞：{line.yao_ci}")
            lines.append("")

        # What this change means
        lines.append(f"  动变含义：{_describe_line_change(line, question_type, chart)}")

        # Interaction with other active elements
        lines.append(f"  {_describe_line_interactions(line, chart)}")

        # 十二长生 interpretation
        cs_meaning = _get_chang_sheng_line_meaning(line.chang_sheng)
        if cs_meaning:
            lines.append(f"  十二长生提示：{cs_meaning}")

    # Multiple dongyao interaction
    if len(chart.changing_lines) > 1:
        lines.append("")
        lines.append("【多爻发动综合判断】")
        lines.append(_describe_multi_dongyao(chart))

    return "\n".join(lines)


def _describe_line_change(line: YaoLine, question_type: str,
                          chart: LiuYaoChart) -> str:
    """Describe what a specific changing line means."""
    parts = []

    # The nature of the change
    if line.is_yang:
        parts.append(f"老阳变阴（⚌→⚋）：阳刚之气转柔，主动转为被动，公开转为隐蔽。")
    else:
        parts.append(f"老阴变阳（⚍→⚊）：阴柔之气转刚，被动转为主动，暗昧转为明朗。")

    # What position means
    pos_meanings = {
        1: "初爻为事情的初始和根基。此爻发动，暗示事情的开端有变数，或者根基层面正在发生动摇。事情的起因或初始条件可能面临修正。",
        2: "二爻为内卦之中位，代表内在条件、自身能力或中间管理层。此爻发动，内在因素在变化，可能是自身心态或能力在转变。",
        3: "三爻为内卦之上，处于内外交界处。此爻发动，暗示内部与外部之间的过渡出现问题，或者事情正在从内部向外部转化。是重要的转折点。",
        4: "四爻为外卦之初，代表外部条件的开始。此爻发动，外部环境在变化，可能出现新的机遇或挑战。靠近五爻（君位），可获上位之助。",
        5: "五爻为君位，是事情的核心和主导力量所在。此爻发动，整个局面的主导权在发生变化。如果是吉动，则大势向好；凶动则需高度警惕。",
        6: "上爻为事情的终结和最终走向。此爻发动，预示最后的结局存在变数，或者事情已到穷极必变之时。过刚则折，过柔则靡。",
    }
    parts.append(pos_meanings.get(line.position, ""))

    # Question-type-specific overlay
    if line.shi_ying == "世":
        parts.append(f"★ 此动爻临世爻，变化与你自身直接相关。你的态度、行动或处境将发生关键转变。")
    elif line.shi_ying == "应":
        parts.append(f"★ 此动爻临应爻，变化与对方、外部环境或事情本身有关。关键变量在外部而非你自身。")

    return "\n".join(parts)


def _describe_line_interactions(line: YaoLine, chart: LiuYaoChart) -> str:
    """Describe how the changing line interacts with month/day pillars and other lines."""
    parts = []

    day_branch = chart.day_branch
    month_zhi = ""
    if hasattr(chart.four_pillars['month'], 'branch'):
        month_zhi = chart.four_pillars['month'].branch
    else:
        month_zhi = str(chart.four_pillars['month'])[1]

    line_zhi = line.zhi

    # Check if 月建 or 日建 冲动 this line
    chong_this = get_chong_branch(line_zhi)
    if chong_this == month_zhi:
        parts.append(f"  月建「{month_zhi}」冲动此爻（{line_zhi}），月内此爻所主之事有大的变动或突破。若用神在此爻则当月即有转机。")
    if chong_this == day_branch:
        parts.append(f"  日建「{day_branch}」冲动此爻（{line_zhi}），日内有突发事件推动事情发展。此爻之事近在眼前。")

    # Check if 月建 or 日建 合此爻
    he_this = get_liuhe_branch(line_zhi)
    if he_this == month_zhi:
        parts.append(f"  月建「{month_zhi}」与此爻六合，月内有外部力量将此事「合住」，事情可能被拖延或需要配合他人才能推进。")
    if he_this == day_branch:
        parts.append(f"  日建「{day_branch}」与此爻六合，近有和合之事，利于合作、协调、签约。")

    # 同级同类分析
    for other in chart.original_lines:
        if other.position == line.position:
            continue
        if other.liuqin == line.liuqin and other.is_changing:
            parts.append(f"  另有一「{line.liuqin}」爻（第{other.position}爻）同时发动，{line.liuqin}之气特别旺盛，所主之事势头强劲。")
            break

    if not parts:
        parts.append(f"  此爻未受月建/日建直接冲动或合绊，转变以自身规律进行，不属于被外部强行触发的变动。")

    return "\n".join(parts)


def _get_chang_sheng_line_meaning(state: str) -> str:
    meanings = {
        "长生": "此爻正处于「长生」阶段，如初生之犊，充满生机和可能性。此时布局最为有利，是播种希望的好时机。",
        "沐浴": "处于「沐浴」阶段，事情尚不稳定，如同婴儿脆弱期。须小心呵护，此阶段容易受外界影响而波动。",
        "冠带": "「冠带」之期，如人成年加冠，开始获得社会认可。此爻之事已摆脱稚嫩，走上正轨。",
        "临官": "「临官」即禄位，是此爻最强的位置之一。力量充足，正当其位。此刻宜大胆行动，成功的可能性极大。",
        "帝旺": "「帝旺」极盛，是此爻的巅峰时刻。但要注意盛极将衰，趁着最高点时顺势收网。",
        "衰": "「衰」位表示力量开始减退，如日过中天。此爻之事已过了最佳时期，后劲不足。",
        "病": "「病」位代表遇到问题，此爻之事目前处于病态，有缺陷或障碍需要修复和调养。",
        "死": "「死」位表示此爻之事已经走到尽头，旧模式宣告终结。死而后生，新一轮循环即将开始。",
        "墓": "「墓」为入库收藏，此爻之事被困住、无法施展。如同被关在笼中，暂时无法自由行动。需耐心等待出墓之日。",
        "绝": "「绝」为气数将尽，此爻之事几乎无望。但绝处逢生，同时意味着新生的前奏。",
        "胎": "「胎」如母怀胎，新事物在暗中孕育。表面平静但内里有新的可能在生成。",
        "养": "「养」为胎儿成长阶段，此爻之事在暗中积蓄力量，虽然表面无动静，但实力在悄悄增长。",
    }
    return meanings.get(state, "")


def _describe_multi_dongyao(chart: LiuYaoChart) -> str:
    """Describe the interaction of multiple changing lines."""
    lines = []
    positions = chart.changing_lines

    if len(positions) >= 3:
        lines.append("三爻以上发动，事情较为复杂，变化层次多且互相影响。建议把握核心的一条主线，不要被过多的支线分散注意力。")

    # Check for specific patterns
    for i, p1 in enumerate(positions):
        for p2 in positions[i + 1:]:
            line1 = chart.original_lines[p1 - 1]
            line2 = chart.original_lines[p2 - 1]

            # 六合
            if get_liuhe_branch(line1.zhi) == line2.zhi:
                lines.append(f"第{p1}爻（{line1.zhi}）与第{p2}爻（{line2.zhi}）为六合关系，两个动爻相互呼应，彼此支持，事情的多个方面将协同发展。")
            # 相冲
            if get_chong_branch(line1.zhi) == line2.zhi:
                lines.append(f"第{p1}爻（{line1.zhi}）与第{p2}爻（{line2.zhi}）相冲，两个动爻相互冲突，事情内部存在矛盾和对立的力量。需要做出取舍。")
            # 三合 check (with day/month)
            for p3 in positions:
                if p3 <= p2:
                    continue
                line3 = chart.original_lines[p3 - 1]
                tri = sorted([line1.zhi, line2.zhi, line3.zhi])
                tri_set = set(tri)
                for group in [{"申", "子", "辰"}, {"亥", "卯", "未"},
                              {"寅", "午", "戌"}, {"巳", "酉", "丑"}]:
                    if tri_set == group:
                        wx_map = {"申子辰": "水", "亥卯未": "木", "寅午戌": "火", "巳酉丑": "金"}
                        wx = wx_map.get("".join(sorted(tri)), "")
                        lines.append(f"★ 第{p1}、{p2}、{p3}爻构成三合「{wx}」局！三爻联动形成强大的合力，事情首尾呼应、三方协力。此事有强大的推动力，不可等闲视之。")
                        break

    return "\n".join(lines) if lines else "多爻发动但无明显对冲或合局关系，各变化相对独立发展。"


# ═══════════════════════════════════════════════════════════════════════════════
# Section 4: 用神分析 (Yong Shen Analysis)
# ═══════════════════════════════════════════════════════════════════════════════

def _analyze_yongshen(chart: LiuYaoChart, question_type: str) -> str:
    """Detailed 用神 analysis."""
    analysis = compute_yongshen_analysis(chart, question_type)
    yongshen_type = analysis["type"]
    lines = []

    if not yongshen_type:
        lines.append("以「综合」占问，未指定具体用神。")
        lines.append("以下分析将涵盖所有六亲在课传中的表现，请结合自身情况参考。")
        lines.append("")
        lines.append("各六亲分布情况：")
        for line in chart.original_lines:
            extra = " [世]" if line.shi_ying == "世" else " [应]" if line.shi_ying == "应" else ""
            extra += " [动]" if line.is_changing else ""
            extra += f" [{line.chang_sheng}]"
            lines.append(f"  第{line.position}爻（{line.position_name}）：{line.liuqin}{extra} — {line.gan}{line.zhi}（{line.line_wuxing}）")
        return "\n".join(lines)

    lines.append(f"所问类别：{question_type}")
    lines.append(f"用神：六亲之「{yongshen_type}」")
    lines.append("")

    if not analysis["found"]:
        lines.append(f"⚠ 用神「{yongshen_type}」在卦中没有出现。")
        lines.append("")
        lines.append("这可能意味着：")
        lines.append("  1. 所问之事在当前的时机尚不成熟，卦象中缺乏明显的指示。")
        lines.append("  2. 事情的关键条件还未具备，需要等待或创造相应的条件。")
        lines.append(f"  3. 你可以考虑向卦中「伏神」——即本宫纯卦中对应位置的「{yongshen_type}」爻来寻找线索。")
        lines.append("")
        lines.append("建议：换个角度或等待更合适的时机再问。也可观察世爻的状态来判断自身的处境。")
        return "\n".join(lines)

    lines.append(f"✓ 用神「{yongshen_type}」在卦中出现，共{len(analysis['positions'])}处：")
    lines.append("")

    for detail in analysis["details"]:
        pos = detail["position"]
        lines.append(f"{'─' * 40}")
        lines.append(f"▶ 用神所在：第{pos}爻（{detail['position_name']}）")
        lines.append(f"  干支：{detail['gan']}{detail['zhi']}（{BRANCH_WUXING_MAP.get(detail['zhi'], '')}）")
        lines.append(f"  六神：{detail['liushen']}")
        lines.append(f"  十二长生状态：{detail['chang_sheng']}")
        lines.append(f"  月建：{detail['month_strength']}")
        lines.append(f"  日建：{detail['day_strength']}")
        if detail["shi_ying"]:
            lines.append(f"  位置：{detail['shi_ying']}爻")
        if detail["position_note"]:
            lines.append(f"  {detail['position_note']}")

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════════════
# Section 5: 世应分析 (Shi-Ying Analysis)
# ═══════════════════════════════════════════════════════════════════════════════

def _analyze_shiying(chart: LiuYaoChart, question_type: str) -> str:
    """Analyze the relationship between 世爻 and 应爻."""
    original = chart.original_gua
    shi_pos = original.shi
    ying_pos = original.ying

    shi_line = chart.original_lines[shi_pos - 1]
    ying_line = chart.original_lines[ying_pos - 1]

    lines = []
    lines.append(f"世爻：第{shi_pos}爻（{shi_line.position_name}）")
    lines.append(f"  干支：{shi_line.gan}{shi_line.zhi}（{shi_line.line_wuxing}）")
    lines.append(f"  六亲：{shi_line.liuqin}  |  六神：{shi_line.liushen}")
    lines.append(f"  十二长生：{shi_line.chang_sheng}  |  {'动爻' if shi_line.is_changing else '静爻'}")
    lines.append("")
    lines.append(f"应爻：第{ying_pos}爻（{ying_line.position_name}）")
    lines.append(f"  干支：{ying_line.gan}{ying_line.zhi}（{ying_line.line_wuxing}）")
    lines.append(f"  六亲：{ying_line.liuqin}  |  六神：{ying_line.liushen}")
    lines.append(f"  十二长生：{ying_line.chang_sheng}  |  {'动爻' if ying_line.is_changing else '静爻'}")
    lines.append("")

    # 世应生克
    shi_wx = shi_line.line_wuxing
    ying_wx = ying_line.line_wuxing

    lines.append("【世应关系判断】")
    if WUXING_SHENG.get(shi_wx) == ying_wx:
        lines.append(f"世生应（{shi_wx}→{ying_wx}）：你为对方或事情付出较多，属于主动付出的格局。事情的发展依赖于你的持续投入。")
    elif WUXING_SHENG.get(ying_wx) == shi_wx:
        lines.append(f"应生世（{ying_wx}→{shi_wx}）：对方或事情在反向支持你，外部条件对你有利。大吉。求人办事、谈合作尤其有利。")
    elif WUXING_KE.get(shi_wx) == ying_wx:
        lines.append(f"世克应（{shi_wx}克{ying_wx}）：你能主导局面，控制事情的走向。主动权在你手中。适合竞争和主动出击。")
    elif WUXING_KE.get(ying_wx) == shi_wx:
        lines.append(f"应克世（{ying_wx}克{shi_wx}）：外部环境对你不利，对方或事情给你带来压力。宜以柔克刚、迂回应对。")
    else:
        lines.append(f"世应五行同为{shi_wx}（比和）：你和对方势均力敌，事情和谐但缺乏推动力。需要通过外部力量打破平衡。")

    # 世应地支关系
    shi_zhi = shi_line.zhi
    ying_zhi = ying_line.zhi
    if get_chong_branch(shi_zhi) == ying_zhi:
        lines.append(f"世应地支相冲（{shi_zhi}↔{ying_zhi}）：你与事情/对方存在根本性的对抗或对立。强行推进可能导致冲突。宜寻找调和之法。")
    if get_liuhe_branch(shi_zhi) == ying_zhi:
        lines.append(f"世应地支六合（{shi_zhi}↔{ying_zhi}）：你与事情/对方有天然的契合度，沟通顺畅，配合默契。大吉之象。")

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════════════
# Section 6: 六兽分析 (Six Beasts Analysis)
# ═══════════════════════════════════════════════════════════════════════════════

def _analyze_liushen(chart: LiuYaoChart) -> str:
    """Analyze 六神/六兽 influence on key lines."""
    lines = []
    lines.append("六神分布（按爻位）：")
    for line in chart.original_lines:
        extra = ""
        if line.shi_ying == "世":
            extra = " ◀ 世爻"
        elif line.shi_ying == "应":
            extra = " ◀ 应爻"
        if line.is_changing:
            extra += " [动]"
        lines.append(f"  第{line.position}爻：{line.liushen}{extra}")

    # Focus on key lines
    lines.append("")
    lines.append("关键爻位六神提示：")

    for line in chart.original_lines:
        if line.shi_ying == "世" or line.shi_ying == "应" or line.is_changing:
            shen_meaning = LIUSHEN_MEANING.get(line.liushen, "")
            tag = ""
            if line.shi_ying == "世":
                tag = "世爻"
            elif line.shi_ying == "应":
                tag = "应爻"
            if line.is_changing:
                tag += "（动爻）" if tag else "动爻"
            lines.append(f"  ▸ {line.position_name}({tag})临「{line.liushen}」：{shen_meaning}")

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════════════
# Section 7: 应期预测 (Ying Qi / Timing Prediction)
# ═══════════════════════════════════════════════════════════════════════════════

def _predict_yingqi(chart: LiuYaoChart, question_type: str,
                    question_detail: str) -> str:
    """
    Predict specific timing (应期).

    Rules of 应期:
    1. 用神旺相：逢合之日/月为应；用神衰弱：逢生旺之日/月为应
    2. 用神安静：逢冲之日/月为应；用神发动：逢合之日/月为应
    3. 用神旬空：出旬之日/月为应
    4. 用神入墓：冲墓之日/月为应
    5. 用神月破：出月或填实之日为应
    6. 动爻逢合为应期
    """
    day_stem = chart.day_stem
    day_branch = chart.day_branch
    month_zhi = ""
    if hasattr(chart.four_pillars['month'], 'branch'):
        month_zhi = chart.four_pillars['month'].branch
    else:
        month_zhi = str(chart.four_pillars['month'])[1]

    yongshen_type = YONGSHEN_MAP.get(question_type)
    lines = []
    lines.append("╔══════════════════════════════════════╗")
    lines.append("║     ⏳ 应 期 推 断 ⏳            ║")
    lines.append("╚══════════════════════════════════════╝")
    lines.append("")

    if not yongshen_type:
        # For 综合, use shi line as reference
        shi_line = chart.original_lines[chart.original_gua.shi - 1]
        lines.append(f"综合占问，以世爻（第{chart.original_gua.shi}爻，{shi_line.gan}{shi_line.zhi}）为参考进行应期推断。")
        lines.append("")
        lines.extend(_compute_yingqi_for_line(shi_line, day_branch, month_zhi, "世爻"))
    else:
        analysis = compute_yongshen_analysis(chart, question_type)
        if not analysis["found"]:
            lines.append(f"用神「{yongshen_type}」未在卦中出现，应期推断存在困难。")
            lines.append("以下基于世爻状态给出参考时间：")
            shi_line = chart.original_lines[chart.original_gua.shi - 1]
            lines.extend(_compute_yingqi_for_line(shi_line, day_branch, month_zhi, "世爻"))
        else:
            for i, detail in enumerate(analysis["details"]):
                pos = detail["position"]
                line = chart.original_lines[pos - 1]
                if i == 0:
                    lines.append(f"基于用神「{yongshen_type}」（第{pos}爻，{line.gan}{line.zhi}）进行应期推断：")
                else:
                    lines.append(f"另有一处用神（第{pos}爻，{line.gan}{line.zhi}），其应期可能不同：")
                lines.append("")
                lines.extend(_compute_yingqi_for_line(line, day_branch, month_zhi,
                                                       f"用神「{yongshen_type}」"))

    return "\n".join(lines)


def _compute_yingqi_for_line(line: YaoLine, day_branch: str, month_zhi: str,
                              label: str) -> list[str]:
    """Compute specific yingqi timing for a given line."""
    lines = []
    zhi = line.zhi
    cs = line.chang_sheng

    # 1. Based on 十二长生 state
    lines.append(f"【基于十二长生「{cs}」推断】")

    if cs in ("长生", "冠带", "临官", "帝旺"):
        lines.append(f"  {label}处于「{cs}」旺相之位，事情已经在有利状态。")
        # When in wang xiang, the yingqi is when it's "合" (combined/focused)
        he_zhi = get_liuhe_branch(zhi)
        lines.append(f"  → 应期在逢合之时：即「{he_zhi}」月/日（{_branch_to_calendar_approx(he_zhi)}），事情将有一个明确的聚焦点或成果。")
    elif cs in ("病", "死", "绝"):
        lines.append(f"  {label}处于「{cs}」衰病之位，目前局势不利。")
        # When weak, the yingqi is when it gains strength
        sheng_zhi = _find_sheng_branch(zhi)
        lines.append(f"  → 应期在逢生旺之时：即「{sheng_zhi}」月/日（{_branch_to_calendar_approx(sheng_zhi)}），力量恢复之时方有转机。")
        # Also when it's chong (冲) to stir things up
        chong_zhi = get_chong_branch(zhi)
        lines.append(f"  → 另一可能应期为冲开之时：「{chong_zhi}」月/日（{_branch_to_calendar_approx(chong_zhi)}），变动带来转机。")
    elif cs == "墓":
        lines.append(f"  {label}入「墓」，事情被压制、拖延。")
        chong_mu = get_chong_branch(zhi)
        lines.append(f"  → 应期在冲墓之时：即「{chong_mu}」月/日（{_branch_to_calendar_approx(chong_mu)}），被冲破之日便是解脱之时。")
    elif cs in ("胎", "养"):
        lines.append(f"  {label}在「{cs}」之中，事情尚在孕育培养阶段。")
        lines.append(f"  → 应期较远，大约需要{_estimate_time_for_state(cs)}之后方有实质进展。")
        lines.append(f"  → 具体来看，当{label}之爻得月建或日建生扶时（约在{_branch_to_calendar_approx(_find_sheng_branch(zhi))}），会有明显进展。")
    else:
        lines.append(f"  {label}在「{cs}」，需结合具体情况判断。")

    # 2. Based on whether the line is changing
    if line.is_changing:
        lines.append("")
        lines.append("【基于动爻状态推断】")
        he_zhi = get_liuhe_branch(zhi)
        lines.append(f"  动爻逢合为应：动爻在「{he_zhi}」月/日（{_branch_to_calendar_approx(he_zhi)}），事情将有定论。")
        lines.append(f"  动爻所主的变动已经触发，若一切顺利，短则{_estimate_days_from_branch(zhi, day_branch)}天左右可见分晓。")
    else:
        lines.append("")
        lines.append("【基于静爻状态推断】")
        chong_zhi = get_chong_branch(zhi)
        lines.append(f"  静爻逢冲为应：静爻在受到「{chong_zhi}」冲动之时，事情才会被激活。")
        lines.append(f"  如在{_branch_to_calendar_approx(chong_zhi)}之前无动静，事情可能持续维持现状。")

    # 3. Day/Month interaction
    lines.append("")
    lines.append("【基于日建月建关系推断】")
    if get_chong_branch(zhi) == day_branch:
        lines.append(f"  日建「{day_branch}」正在冲动此爻（{zhi}），当前已有变动之机。近在眼前，三日内必有消息或变化。")
    elif get_liuhe_branch(zhi) == day_branch:
        lines.append(f"  日建「{day_branch}」与此爻六合，当前正有和合之事在发生。事情已在进行中。")
    elif get_chong_branch(zhi) == month_zhi:
        lines.append(f"  月建「{month_zhi}」冲动此爻（{zhi}），本月是大关节点。最迟月末将有重大变化。")
    elif get_liuhe_branch(zhi) == month_zhi:
        lines.append(f"  月建「{month_zhi}」与此爻六合，本月有外部力量在支持和促成。事情在本月内应有所进展。")

    # 4. Sand-he analysis
    lines.append("")
    lines.append("【三合局应期参考】")
    sanhe = get_sanhe_branches(zhi)
    lines.append(f"  此爻（{zhi}）所在的三合局为：{'、'.join(sanhe)}")
    lines.append(f"  三合局齐全之时（三个地支在月/日/年中凑齐），是事情完成的标志性时间点。")
    # Find which one is missing relative to current month/day
    present = set()
    present.add(month_zhi)
    present.add(day_branch)
    missing = [b for b in sanhe if b not in present]
    if missing:
        lines.append(f"  当前月建（{month_zhi}）和日建（{day_branch}）中，三合局尚缺「{'、'.join(missing)}」。")
        lines.append(f"  当「{missing[0]}」出现时（约在{_branch_to_calendar_approx(missing[0])}），三合局完备，事情将有质的飞跃。")

    return lines


def _find_sheng_branch(zhi: str) -> str:
    """Find the branch that generates (生) the given branch."""
    zhi_wx = BRANCH_WUXING_MAP.get(zhi, "")
    for wx, target in WUXING_SHENG.items():
        if target == zhi_wx:
            # Find a branch with this generating wuxing
            for b, w in BRANCH_WUXING_MAP.items():
                if w == wx:
                    return b
    return zhi


def _branch_to_calendar_approx(branch: str) -> str:
    """Approximate a branch to a Chinese calendar month or time description."""
    cal_map = {
        "子": "农历十一月前后（公历约12月）",
        "丑": "农历十二月前后（公历约1月）",
        "寅": "农历正月前后（公历约2月）",
        "卯": "农历二月前后（公历约3月）",
        "辰": "农历三月前后（公历约4月）",
        "巳": "农历四月前后（公历约5月）",
        "午": "农历五月前后（公历约6月）",
        "未": "农历六月前后（公历约7月）",
        "申": "农历七月前后（公历约8月）",
        "酉": "农历八月前后（公历约9月）",
        "戌": "农历九月前后（公历约10月）",
        "亥": "农历十月前后（公历约11月）",
    }
    return cal_map.get(branch, branch + "月")


def _estimate_days_from_branch(zhi1: str, zhi2: str) -> str:
    """Estimate days between two branches in the branch cycle."""
    idx1 = BRANCH_ORDER_LIST.index(zhi1)
    idx2 = BRANCH_ORDER_LIST.index(zhi2)
    diff = (idx1 - idx2) % 12
    if diff == 0:
        return "7-10"
    days = diff * 3
    return f"{days}-{days + 5}"


def _estimate_time_for_state(state: str) -> str:
    """Estimate time for 胎/养 states."""
    if state == "胎":
        return "三个月至半年"
    elif state == "养":
        return "一至三个月"
    return "一段时间"


# ═══════════════════════════════════════════════════════════════════════════════
# Section 8: 行动建议 (Action Advice)
# ═══════════════════════════════════════════════════════════════════════════════

def _action_advice(chart: LiuYaoChart, question_type: str,
                   question_detail: str) -> str:
    """Specific, actionable advice."""
    lines = []

    # Base on hexagram nature
    original = chart.original_gua
    shi_line = chart.original_lines[original.shi - 1]

    lines.append("【针对当前卦象的行动建议】")
    lines.append("")

    # 1. Timing advice
    if shi_line.chang_sheng in ("长生", "冠带", "临官", "帝旺"):
        lines.append("⏰ 时机判断：当前时机较为有利，世爻旺相。建议尽快行动，不宜拖延。趁着势头好时果断推进。")
    elif shi_line.chang_sheng in ("墓", "绝", "死"):
        lines.append("⏰ 时机判断：当前处于低谷期，世爻气弱。现在不是硬来的好时机。建议养精蓄锐、等待转机。")
        chong_shi = get_chong_branch(shi_line.zhi)
        lines.append(f"   预计转机出现在「{chong_shi}」当令之时（{_branch_to_calendar_approx(chong_shi)}），届时再做打算。")
    elif shi_line.chang_sheng in ("胎", "养"):
        lines.append("⏰ 时机判断：事情尚在酝酿中，不宜过早曝光。暗中准备、积蓄力量是当前最好的策略。")
    else:
        lines.append("⏰ 时机判断：需观望等待。在行动之前，请确保掌握了足够的信息。")

    # 2. Strategy advice based on shi/ying relationship
    shi_wx = shi_line.line_wuxing
    ying_line = chart.original_lines[original.ying - 1]
    ying_wx = ying_line.line_wuxing

    lines.append("")
    if WUXING_KE.get(shi_wx) == ying_wx:
        lines.append("🎯 策略：主动出击。你能掌控局面，主动权在你手中。直接面对问题、积极行动是最佳策略。")
    elif WUXING_KE.get(ying_wx) == shi_wx:
        lines.append("🎯 策略：以柔克刚。目前外部环境对你有压力，正面硬碰硬不是好选择。迂回前进、借力打力。宜寻求贵人或合作伙伴的帮助来分担压力。")
    elif WUXING_SHENG.get(shi_wx) == ying_wx:
        lines.append("🎯 策略：心甘情愿地付出，但要守住底线。你的投入最终会有回报，但需要耐心。不宜过度透支自己。")
    elif WUXING_SHENG.get(ying_wx) == shi_wx:
        lines.append("🎯 策略：顺势而为。外部条件对你有天然的助力，不用太费力便能推进事情。珍惜当前的有利时机，但不可太依赖外部。")
    else:
        lines.append("🎯 策略：稳扎稳打。世应比和，局势平稳但需要你自己去推动。没有明显的外部助力或阻力，成败全在自身。")

    # 3. Question-type specific advice
    lines.append("")
    advice_map = _get_question_specific_advice(question_type, chart)
    lines.append(advice_map)

    # 4. Key alert
    lines.append("")
    lines.append("【特别提醒】")
    # Check for warnings
    warnings = []
    for line in chart.original_lines:
        if line.liushen == "白虎" and line.is_changing:
            warnings.append(f"「白虎」在{line.position_name}发动，须注意安全、健康或法律方面的风险。近期避免危险活动。")
        if line.liushen == "玄武" and line.is_changing:
            warnings.append(f"「玄武」在{line.position_name}发动，须防范小人、盗窃、欺诈。重要事务务必通过正规渠道。")
        if line.chang_sheng == "死" and line.shi_ying == "世":
            warnings.append("世爻逢「死」地，自身状态需要调整。凡事不可太勉强，身体健康是第一位的。")

    if warnings:
        for w in warnings[:3]:
            lines.append(f"  ⚠ {w}")
    else:
        lines.append("  当前卦象无特殊凶险警示。按常规行事即可，不必过度担忧。")

    lines.append("")
    lines.append("※ 以上为六爻卦象的详细解析。术数推断仅供参考，最终决断和行动的责任在于你自己。")
    lines.append("※ 卦象显示的是趋势和可能性，人为的努力和正确的选择可以改变结果。")

    return "\n".join(lines)


def _get_question_specific_advice(question_type: str, chart: LiuYaoChart) -> str:
    """Get question-type specific actionable advice."""
    original = chart.original_gua

    advice = {
        "事业": (
            f"💼 事业建议："
            f"当前「{original.name}」卦象之下，事业策略应以"
            f"{'积极进取' if original.palace_wuxing in ('金','火') else '稳扎稳打' if original.palace_wuxing in ('土','木') else '灵活应变'}为主。"
            f"重点看「官鬼」爻（事业星）的动静。"
            f"若官鬼爻旺相且不空亡，求职升迁有望；若衰弱或空亡，宜先提升自身能力再图发展。"
            f"建议在应期到来之前做好万全准备——机会总是留给有准备的人。"
        ),
        "财运": (
            f"💰 财运建议："
            f"「{original.name}」卦对财运的暗示："
            f"需关注「妻财」爻的状态。"
            f"若妻财爻旺相，求财有望，但要注意财多身弱（自身承受力不足）的问题。"
            f"若妻财爻衰弱，宜保守理财，减少不必要开支。"
            f"投资方面，在应期到来前不宜重仓，等待明确的信号再出手。"
        ),
        "感情": (
            f"💕 感情建议："
            f"「{original.name}」卦象对感情的提示："
            f"重点看世应关系——世为你，应为对方。"
            f"若世应相生相合，感情顺利和谐；若相冲相克，则需多加沟通和包容。"
            f"单身求偶者看「妻财/官鬼」爻的旺衰；已婚者重点维护世应关系的平衡。"
            f"感情之事，卦象只是参考，真心和行动才是关键。"
        ),
        "健康": (
            f"🏥 健康建议："
            f"「{original.name}」卦象对健康的提示："
            f"「子孙」爻为医药星，若子孙旺相，求医问药有效；若衰弱，需多方寻求治疗方案。"
            f"「白虎」若在卦中出现且发动，须特别注意安全和意外伤害。"
            f"不论卦象如何，保持良好的作息、定期体检才是健康之本。"
        ),
        "考试": (
            f"📚 考试学业建议："
            f"「{original.name}」卦象对学业的提示："
            f"「父母」爻为文书星、考试星。若父母爻旺相，考试发挥佳；若衰弱，需加倍努力准备。"
            f"考前冲刺的时间节点可参考应期推断中提到的日期。"
            f"学习之道在于持之以恒，卦象提示的只是你当前的准备状态。"
        ),
        "出行": (
            f"✈️ 出行建议："
            f"「{original.name}」卦象对出行的提示："
            f"出行之事看动爻——若动爻旺相且临吉神，出行顺利；若有「白虎」「玄武」临动爻，宜注意安全和防范。"
            f"出行的最佳时机可参考应期推断中的时间建议。"
        ),
        "合作": (
            f"🤝 合作建议："
            f"「{original.name}」卦象对合作的提示："
            f"合作之事重点看世应关系——世应相生相合则合作顺利，相冲相克则难以长久。"
            f"「兄弟」爻代表合作伙伴/竞争对手。兄弟爻旺可能是竞争者强，也可能是合作者多。"
            f"合同签约之类宜在世应相合之日进行。"
        ),
        "子女": (
            f"👶 子女生育建议："
            f"「{original.name}」卦象对子女的提示："
            f"「子孙」爻为子女星。子孙爻旺相则子女运佳，若弱或有冲克，则需要更多耐心和关爱。"
            f"生育之事看子孙爻是否得时得地，结合应期推断中的时间窗口参考。"
        ),
    }

    default = (
        f"综合建议："
        f"「{original.name}」卦象总体所示，你当前处于一个需要审时度势的阶段。"
        f"不急不躁、稳妥行事是这个阶段的主旋律。"
        f"请结合以上各章节的分析，综合判断适合的行动时机和策略。"
    )

    return advice.get(question_type, default)
