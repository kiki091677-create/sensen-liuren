"""
Da Liu Ren (大六壬) — Interpretation engine (解课).
Analyzes a FullChart and produces structured divination text.

Usage:
    from interpretation import interpret
    result = interpret(chart, question_type="事业", question_detail="我能升职吗")
"""

from dataclasses import dataclass
from .models import FullChart
from .constants import (
    Stem, Branch, STEM_NAMES, BRANCH_NAMES, BRANCH_ORDER,
    STEM_WUXING, BRANCH_WUXING, WUXING_SHENG, WUXING_KE,
    STEM_YIN_YANG, BRANCH_YIN_YANG, STEM_LODGE,
    CHONG, LIU_HE, SAN_HE_GROUPS, SAN_HE_WUXING, get_san_he_group,
    XING, HAI, PO, SELF_XING,
    MU_KU, CHANG_SHENG,
    SI_MENG, SI_ZHONG, SI_JI,
    GENERAL_NAMES, MONTH_GENERAL_NAMES,
)
from .hidden_stems import compute_hidden_stems
from .six_relations import compute_six_relations, compute_lesson_liuqin


# ═══════════════════════════════════════════════════════════════════════════════
# Twelve Growth Stages (十二长生) — positions relative to day stem
# ═══════════════════════════════════════════════════════════════════════════════

CHANG_SHENG_ORDER = ["长生", "沐浴", "冠带", "临官", "帝旺", "衰", "病", "死", "墓", "绝", "胎", "养"]

CHANG_SHENG_MEANING: dict[str, str] = {
    "长生": "万物开始生长，事情正处于起步阶段，充满生机与可能性。吉，主新生、开端、希望。",
    "沐浴": "如人初生沐浴，柔弱易受伤害，事情尚不稳定。主变化、波动、需要小心呵护。",
    "冠带": "渐长成人，开始建立社会地位。事情逐步走上正轨，主成长、积累、获得认可。",
    "临官": "事业有成，正当其位。主事情处于最佳状态，权力、地位、发展均佳。为最吉之位。",
    "帝旺": "极盛之巅，万物鼎盛。主事情达到顶点，但也暗示盛极将衰，须防物极必反。",
    "衰": "盛极而衰，力量开始减弱。主事情由高潮转向平淡，需要调整心态，顺势而为。",
    "病": "如人患病，状态不佳。主事情遇到困难、阻碍，力量虚弱，需要反思和休整。",
    "死": "气数已尽，事情终结。主结束、终结、转折点，旧的不去新的不来。",
    "墓": "入于墓库，收藏闭藏。主事情停滞、被困、需等待时机。也主积蓄力量。",
    "绝": "气息几乎断绝，极度衰弱。主事情面临消失，但也暗含绝处逢生之机。",
    "胎": "如母怀胎，新一轮开始孕育。主新的希望、计划在酝酿中，时机未到但可期待。",
    "养": "胎儿成长，积蓄力量。主事情在暗中积蓄，表面平静但内在在成长。",
}


def get_chang_sheng_state(day_stem: Stem, branch: Branch) -> str:
    """Get the 十二长生 stage of a branch relative to the day stem."""
    chang_sheng_base = CHANG_SHENG[day_stem]  # The 长生 position for this stem
    base_idx = BRANCH_ORDER.index(chang_sheng_base)
    target_idx = BRANCH_ORDER.index(branch)
    offset = (target_idx - base_idx) % 12
    # 阳干顺行，阴干逆行
    if STEM_YIN_YANG[day_stem]:  # 阳干
        state_idx = offset
    else:  # 阴干逆行
        state_idx = (12 - offset) % 12
    return CHANG_SHENG_ORDER[state_idx]


# ═══════════════════════════════════════════════════════════════════════════════
# Seasonal strength (五行旺衰)
# ═══════════════════════════════════════════════════════════════════════════════

def get_seasonal_strength(element: str, month_branch: Branch) -> str:
    """Determine the 旺相休囚死 status of an element in a given month."""
    season_map = {
        Branch.YIN: "春", Branch.MAO: "春", Branch.CHEN: "春",
        Branch.SI: "夏", Branch.WU: "夏", Branch.WEI: "夏",
        Branch.SHEN: "秋", Branch.YOU: "秋", Branch.XU: "秋",
        Branch.HAI: "冬", Branch.ZI: "冬", Branch.CHOU: "冬",
    }
    season = season_map[month_branch]
    if season == "春":
        table = {"木": "旺", "火": "相", "水": "休", "金": "囚", "土": "死"}
    elif season == "夏":
        table = {"火": "旺", "土": "相", "木": "休", "水": "囚", "金": "死"}
    elif season == "秋":
        table = {"金": "旺", "水": "相", "土": "休", "火": "囚", "木": "死"}
    else:  # 冬
        table = {"水": "旺", "木": "相", "金": "休", "土": "囚", "火": "死"}
    return table.get(element, "平")

SEASON_STRENGTH_MEANING: dict[str, str] = {
    "旺": "当令而旺，气势最盛，行事力强。此时行动最有利。",
    "相": "得令而相，气运尚佳，有外界助力。可顺势而为。",
    "休": "生旺已过，力量渐退，宜守不宜攻。需要积蓄能量。",
    "囚": "被时令所困，势单力薄，行事多有阻碍。宜静不宜动。",
    "死": "气数衰微，最弱之时，不可轻举妄动。等待时机转好。",
}


# ═══════════════════════════════════════════════════════════════════════════════
# School interpretations (课体总论) — expanded
# ═══════════════════════════════════════════════════════════════════════════════

SCHOOL_ANALYSIS: dict[str, str] = {
    "元首": (
        "【元首课】天地得位，以上制下，事从外来。此为六壬诸课之首，万事皆吉，"
        "百邪不侵。课象显示乾纲在握，名正言顺，利于主动出击、公开行事。"
        "在职场上多应领导器重、上级提拔；事业上宜顺势而为，不可迟疑。"
        "但须警惕过度自信，大权在握之时更应谨慎决策，否则高处不胜寒。"
        "此课忌阴私暧昧之事，光明正大则无往不利。"
    ),
    "重审": (
        "【重审课】以下犯上，事从内起。此课提示事情的真实原因藏于内部，"
        "需要从根源上审视问题，不可仅看表面。凡事须反复考量，不宜轻率。"
        "在事业上暗示需先处理好内部矛盾再对外行动；感情上暗示关系中有隐秘因素需要厘清。"
        "此课尚可，但须注意：若内部根基不稳，外表再光鲜也终会露陷。"
        "关键在于找到问题的「根」，然后对症下药，方可扭转局面。"
    ),
    "知一": (
        "【知一课】课中有多克，择一而用。此课主事情面前有多条路径，需要做出关键选择。"
        "阴阳比用而知其一，暗示纷繁之中应抓住核心、当机立断，不可犹豫不决。"
        "事业上代表多条路径可选，但只能择其一而全力以赴；感情上暗示需在两者之间做出抉择。"
        "此课也提示：选择比努力更重要，一旦选定便不可回头。"
    ),
    "涉害": (
        "【涉害课】克害深重，事有阻力。此课主事情发展中遇到较大障碍，"
        "并非一帆风顺之象。涉害越深，暗示事情越不简单，需要仔细权衡利弊、"
        "从最难的路径中寻找生路。事业上代表竞争激烈、审批环节复杂；"
        "感情上代表关系中有较大摩擦和障碍。但涉害之课并非都是凶兆——"
        "熬过涉害，反而能获得更大的收获。耐心坚持，终能化解。"
    ),
    "蒿矢": (
        "【蒿矢课】以蒿为箭，遥而射之。主事情从远处而来，或起因于间接因素，"
        "非当面直接之事。事虽有指向，但力道有限，如蒿草做箭，射程不远。"
        "利于谋划长远之事、远程合作、跨地域事务；不利急功近利，短期难见效果。"
        "也暗示事情的主角可能不是你，而是远方的人或事在影响着你。"
    ),
    "弹射": (
        "【弹射课】如弹弓射石，我主动出击。日克辰（或日克神）为弹射，代表你有主动权在手，"
        "可以主动行动。但也暗示自身消耗较大，需要付出相当努力才能成功。"
        "事可成，但不可坐享其成，必须亲力亲为。此课利于主动求职、开拓市场、发起追求。"
    ),
    "虎视": (
        "【虎视课（昴星）】如虎仰视于酉上，阳日昴星。主事情有潜在的危险或强大的对手"
        "在暗中观察。需要提高警惕，不可大意行事。但也代表事情有气势、有力量推动——"
        "虎视眈眈，亦是一种力量。此课提示：要正视对手和风险，化压力为动力。"
        "忌孤军深入，宜联合盟友共同应对。"
    ),
    "冬蛇掩目": (
        "【冬蛇掩目课（昴星）】如冬蛇掩目，蛰伏不动。阴日昴星，主事情进展极为缓慢，"
        "有潜在的因素尚未明朗，如蛇入冬眠，暂时无法行动。宜静不宜动，"
        "等待时机成熟再做决定。此课并非凶兆，而是提示当下不是行动的最佳时机。"
        "强行推动反而容易失败，养精蓄锐方为上策。"
    ),
    "别责": (
        "【别责课】四课不全，别求他路。主事情有缺失、有缺陷，不能按照常规方式处理，"
        "需要另寻他法。事业上暗示原计划有漏洞需要调整；感情上暗示双方关系需从其他方面弥补。"
        "此课的智慧在于「变通」——正面走不通时，换个角度往往柳暗花明。"
        "也提示你可能忽略了某个重要的信息或资源。"
    ),
    "八专": (
        "【八专课】干支同位，事专于一。主事情极为集中、专一，没有旁骛。"
        "独足之象，暗示事情会一直朝着一个方向发展到终点。利于专注投入某一领域；"
        "但若三传俱同（独足），则事情过于单一，缺乏变化和弹性，"
        "一旦方向错误便难以回头。此课提示：专注是好事，但也要留意其他可能性。"
    ),
    "自任": (
        "【自任课（伏吟）】天地不动，刚日自任。主事情需要完全依靠自身力量，"
        "外界帮助有限。进展缓慢但根基稳固。刚日者须承担起责任，主动推动事情。"
        "此课不宜等靠要，必须自己动手。吉祥之处在于：一旦做成，完全是你自己的功劳。"
        "伏吟也主事情漫长，需要极大的耐心。"
    ),
    "自信": (
        "【自信课（伏吟）】天地不动，柔日自信。主事情需要耐心等待，相信自己的判断。"
        "外力难以借助，进展虽慢但根基稳固。柔日者宜内省自修，不可急躁冒进。"
        "此课暗示：静待时机比主动出击更有利。蛰伏期间可以充电学习、完善自我。"
    ),
    "不虞": (
        "【不虞课（伏吟有克）】伏吟而见克，不动之中有变。主事情看似表面平静，"
        "实则有隐患暗藏其中，需要警惕预料之外的变故。如同平静的水面下有暗流涌动。"
        "此课提示：不要被表面现象所迷惑，要深入挖掘潜在的风险和矛盾。"
    ),
    "无依": (
        "【无依课（反吟有克）】天地对冲，有克无依。主事情反复无常、变幻莫测，"
        "缺乏稳定的支撑。计划容易被意外打乱，人事关系多变。此课之下不宜做长期规划，"
        "宜灵活应对、随机应变。但也暗示：变动之中藏有机会，善于抓住变化的人反能获利。"
    ),
    "井栏射": (
        "【井栏射课（反吟无克）】反吟无克，如井栏射箭。主事情虽有动荡反复之外观，"
        "但无实质性的伤害。适用于特定日柱（丁己辛之丑未日），主远行奔走之事。"
        "变动虽多但不足为患，顺势即可。"
    ),
}


# ═══════════════════════════════════════════════════════════════════════════════
# Heavenly General meanings (天将含义)
# ═══════════════════════════════════════════════════════════════════════════════

TIAN_JIANG_MEANING: dict[str, str] = {
    "贵人": "贵人相助，遇事有人扶持，利于求见领导、办理公务、诉讼求情",
    "螣蛇": "虚惊怪异，口舌是非，事有波折或虚假信息，须防欺诈和惊扰",
    "朱雀": "文书消息往来，口舌争论，利于考试文书，不利诉讼争端",
    "六合": "和合喜事，人际和谐，利于合作签约、婚姻嫁娶、合伙经营",
    "勾陈": "田土争讼，事情拖延阻滞，宜耐心处理，不宜急于求成",
    "青龙": "喜庆吉事，升迁发财，百事亨通之吉将，为大吉之兆",
    "天空": "虚诈不实，事多空谈，宜谨慎核实信息，不可轻信人言",
    "白虎": "凶险灾祸，官非血光，疾病伤灾，宜低调谨慎、避免冲突",
    "太常": "宴乐衣帛，平稳安逸，利于日常事务、稳定工作、常规流程",
    "玄武": "盗贼阴私，暗昧不明之事，宜提防小人、谨防被骗被盗",
    "太阴": "阴私密谋，暗中筹划，利于低调行事、秘密运作、暗中布局",
    "天后": "婚姻喜事，阴私庇护，利于感情姻缘、女性贵人、家庭事务",
}


# ═══════════════════════════════════════════════════════════════════════════════
# Six Relations meanings (六亲含义)
# ═══════════════════════════════════════════════════════════════════════════════

LIUQIN_MEANING: dict[str, str] = {
    "父母": "主文书合同、学历、长辈助力、考试成绩。父母爻动主辛劳操心，需付出才有收获。",
    "兄弟": "主同辈朋友、同事、合作伙伴。兄弟爻动主竞争、分财，亦主社交人际之事。",
    "官鬼": "主官职事业、权力地位、上级领导。官鬼爻动亦主官司口舌、压力挑战。女命为夫星。",
    "妻财": "主财运财富、收入物资、经营生意。男命为妻星。妻财爻动主利求财，求财有望。",
    "子孙": "主晚辈下属、子女学生、医药健康。子孙爻动主解忧消灾、化险为夷、求医见愈。",
}


# ═══════════════════════════════════════════════════════════════════════════════
# Key shensha meanings (神煞含义)
# ═══════════════════════════════════════════════════════════════════════════════

SHENSHA_MEANING: dict[str, str] = {
    "太岁": "年内之主，遇之大吉，代表权威、主流力量、大势所趋",
    "岁破": "与太岁相冲，主年内变动、冲突、计划被打乱",
    "驿马": "出行、奔波、变动、迁徙之象，主人在路上或即将出发",
    "桃花": "人缘、感情、社交机会，亦主暧昧之事、吸引力",
    "天喜": "喜事临门，利于婚嫁、庆贺、开业",
    "日德": "自身福气、道德之力，助事情顺遂、逢凶化吉",
    "日禄": "自身资源、收入来源、安身立命之本，衣食无忧之象",
    "羊刃": "刚烈冲动，易有纷争伤害，须克制情绪、避免冲突",
    "长生": "生机勃勃，事情处于上升阶段，新的发展机会",
    "墓": "困顿停滞，事情受阻，宜等待时机，强行推动则劳而无功",
    "华盖": "孤独清高，利于学术、修行、艺术，不利社交聚会",
    "劫煞": "意外灾祸、被抢夺、丢失财物，须加强防范",
    "灾煞": "疾病灾祸，宜注意身体健康、避免危险活动",
    "亡神": "失落、遗忘、事有疏漏，重要事项当反复确认",
    "将星": "领导力、掌控力，利于主管职位、独立决策",
    "天德": "天赐之德，逢凶化吉的贵人星，百事可恃",
    "月德": "月内之德，人际和谐，化解矛盾，温柔化解之力",
    "天医": "医药、康复，利于求医问药、身体恢复",
    "血忌": "血光之灾，宜避开针刀手术之日，注意外伤",
    "生气": "生机、希望、新机会出现，事情有转机",
    "死气": "衰败、结束、事已无望，不如放手",
    "天马": "奔波走动，事在远方，宜出差远行、异地发展",
    "孤辰": "孤独寡合，不利合作与感情，宜独立行事",
    "寡宿": "独守空房，感情冷淡或独居，需要主动社交",
    "破碎": "事物破损、关系破裂、计划失败，须有备用方案",
    "闭口": "沉默、保密、不宜张扬，多做少说",
    "丁马": "文书消息、远行变动，信息密集",
    "五鬼": "口舌是非、小人暗算，须谨言慎行",
    "福星": "福气加持，事情有转机，柳暗花明",
    "地网": "被困受限，难以施展，需要寻找突破口",
    "丧门": "悲伤之事，宜低调行事，不宜大喜大庆",
    "吊客": "阴事、吊唁，不利喜庆，注意家中长辈健康",
    "天罡": "刚猛之气，利于决断，果敢行事",
    "河魁": "隐秘之事，暗中运作，不宜张扬",
}


# ═══════════════════════════════════════════════════════════════════════════════
# Main interpretation function
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class Interpretation:
    school_analysis: str
    three_trans_analysis: str
    four_lessons_analysis: str
    nobleman_analysis: str
    liuqin_judgment: str
    shensha_hints: str
    overall_summary: str


def _bname(b: Branch) -> str:
    return BRANCH_NAMES.get(b, "?")


def _sname(s: Stem | None) -> str:
    return STEM_NAMES.get(s, "?") if s else "空"


def _get_usage(question_type: str) -> str:
    mapping = {
        "事业": "官鬼", "财运": "妻财", "感情": "妻财", "婚姻": "妻财",
        "健康": "子孙", "疾病": "子孙", "考试": "父母", "学业": "父母",
        "出行": "驿马", "合作": "兄弟", "竞争": "兄弟", "子女": "子孙",
        "官运": "官鬼", "生意": "妻财",
    }
    return mapping.get(question_type, "")


def interpret(chart: FullChart, question_type: str = "综合", question_detail: str = "") -> Interpretation:
    P = chart.four_pillars
    L = chart.four_lessons
    T = chart.three_transmissions
    hidden = compute_hidden_stems(P.day)
    rels = compute_six_relations(P.day.stem, T, hidden)
    usage = _get_usage(question_type)

    school = T.school_name
    school_text = SCHOOL_ANALYSIS.get(
        school,
        f"【{school}课】此为特殊课体，须结合具体课传详细分析。"
    )

    three_text = _analyze_three_transmissions(chart, hidden, rels, usage, question_type)
    lessons_text = _analyze_four_lessons(chart, hidden, rels, usage)
    nobleman_text = _analyze_nobleman(chart, hidden)
    liuqin_text = _analyze_liuqin(chart, hidden, rels, question_type, usage)
    shensha_text = _analyze_shensha(chart, hidden, question_type)
    overall = _build_overall(chart, hidden, rels, question_type, question_detail, usage)

    return Interpretation(
        school_analysis=school_text,
        three_trans_analysis=three_text,
        four_lessons_analysis=lessons_text,
        nobleman_analysis=nobleman_text,
        liuqin_judgment=liuqin_text,
        shensha_hints=shensha_text,
        overall_summary=overall,
    )


# ═══════════════════════════════════════════════════════════════════════════════
# 三传分析 — 十二长生 + 天将 + 六亲 + 空亡综合
# ═══════════════════════════════════════════════════════════════════════════════

def _analyze_three_transmissions(chart, hidden, rels, usage, question_type) -> str:
    T = chart.three_transmissions
    P = chart.four_pillars
    lines: list[str] = []

    def get_jiang(branch):
        for p in chart.positions:
            if p.earth_branch == branch:
                return p.tian_jiang
        return ""

    for idx, (name, branch) in enumerate([
        ("初传（事始）", T.chu_chuan),
        ("中传（事中）", T.zhong_chuan),
        ("末传（事终）", T.mo_chuan),
    ]):
        hs = hidden.get(branch)
        jiang = get_jiang(branch)
        lq = rels.get(["初传", "中传", "末传"][idx], "")
        kw = branch in chart.kong_wang
        cs_state = get_chang_sheng_state(P.day.stem, branch)
        cs_meaning = CHANG_SHENG_MEANING.get(cs_state, "")
        branch_wx = BRANCH_WUXING[branch]
        strength = get_seasonal_strength(branch_wx, P.month.branch)
        str_meaning = SEASON_STRENGTH_MEANING.get(strength, "")

        lines.append(f"{'─' * 48}")
        lines.append(f"▶ {name}：{_bname(branch)}（五行{branch_wx}，{cs_state}之位，{strength}气）")

        # 十二长生解读
        cs_lines = _interpret_chang_sheng(cs_state, name, branch, P, question_type)
        lines.extend(cs_lines)

        # 天将解读
        if jiang:
            jiang_meaning = TIAN_JIANG_MEANING.get(jiang, "")
            lines.append(f"  ◈ 天将：{jiang} — {jiang_meaning}")

        # 六亲
        if lq:
            lq_meaning = LIUQIN_MEANING.get(lq, "")
            lines.append(f"  ◈ 六亲：{lq} — {lq_meaning}")
            if usage and lq == usage:
                lines.append(f"    ★ 此为所问「{question_type}」之用神，在三传中出现，主所问之事有课传响应！")

        # 遁干
        if hs:
            lines.append(f"  ◈ 遁干：{_sname(hs)}（{STEM_WUXING[hs]}）")

        # 空亡警告
        if kw:
            lines.append(f"  ⚠ 逢空亡！此传所主之事虚而不实，需至出旬后方有实质进展。不宜在空亡期间做重大决定。")

        # 月内旺衰
        if strength in ("旺", "相"):
            lines.append(f"  ✓ 月令{strength}气当令，此时力量充足，利于行动。")
        elif strength in ("囚", "死"):
            lines.append(f"  ✗ 月令{strength}气衰弱，此时力量不足，宜守不宜攻。{str_meaning}")

    # Check special patterns
    if T.chu_chuan == T.zhong_chuan == T.mo_chuan:
        lines.append("")
        lines.append("🔸 三传俱同（独足课）：此事极为专一，力量集中一处。若方向正确则势如破竹，若方向错误则难以回头。")
    if T.chu_chuan in chart.kong_wang:
        lines.append("")
        lines.append("🔸 初传空亡：事情的开端虚浮不实，可能出现「雷声大雨点小」的情况。")
        lines.append("   宜等待出旬后（约10天）再采取行动，届时方能见到实质进展。")

    # Check if three transmissions form a 三合
    tri_group = (T.chu_chuan, T.zhong_chuan, T.mo_chuan)
    for g in SAN_HE_GROUPS:
        if set(g) == set(tri_group):
            wuxing = SAN_HE_WUXING.get(g, "")
            lines.append(f"🔸 三传成「{wuxing}」三合局：事情首尾呼应、一气呵成，三方力量汇聚。")
            lines.append(f"   此为大吉之象，主事情有始有终，多方合力促成。")

    return "\n".join(lines)


def _interpret_chang_sheng(state: str, stage_name: str, branch: Branch,
                           P, question_type: str) -> list[str]:
    """Interpret the 十二长生 state for a specific transmission."""
    result: list[str] = []
    b = _bname(branch)

    if state == "长生":
        result.append(f"  → {b}为长生之位：此事处于新生阶段，充满希望和可能。")
        result.append(f"    宜积极布局、播种耕耘，不可急于求成。长期来看基础扎实。")
    elif state == "沐浴":
        result.append(f"  → {b}为沐浴之位：事情尚不稳定，如同婴儿出生后的脆弱期。")
        result.append(f"    需小心呵护，防止意外变故。阶段性的波动是正常的。")
    elif state == "冠带":
        result.append(f"  → {b}为冠带之位：事情逐渐走上正轨，开始获得外界认可。")
        result.append(f"    自身能力和地位在稳步提升，是积累的好时期。")
    elif state == "临官":
        result.append(f"  → {b}为临官之位（禄地）：事情处于最佳发展期！权力在手，适合大展拳脚。")
        result.append(f"    此时主动出击、争取机会最为有利。考试、求职、升迁之事尤为吉利。")
    elif state == "帝旺":
        result.append(f"  → {b}为帝旺之位：事情达到顶峰，盛极一时。但须警惕物极必反。")
        result.append(f"    得意之时不可忘形，凡事留有余地，见好就收。")
    elif state == "衰":
        result.append(f"  → {b}为衰位：事情由盛转衰，后劲不足。需调整策略、降低预期。")
        result.append(f"    顺势收敛而非强行推进，保存实力为上。")
    elif state == "病":
        result.append(f"  → {b}为病位：事情遇到困难和阻碍，状态不佳。如同人生病需要调养。")
        result.append(f"    此时宜停下来审视问题所在，不可硬撑。求助他人可以缓解困境。")
    elif state == "死":
        result.append(f"  → {b}为死位：此阶段代表事情的终结或大的转折点。旧模式已经走到尽头。")
        result.append(f"    与其恋恋不舍，不如放手迎接新的开始。死而后生。")
    elif state == "墓":
        result.append(f"  → {b}为墓库之位：事情受阻、被限制、难以施展。如同被困在笼中。")
        result.append(f"    此时强行突破往往耗费巨大而收效甚微。耐心等待时机方为上策。")
        result.append(f"    墓也主积蓄——在困顿中积累的力量，出墓之日将势不可挡。")
    elif state == "绝":
        result.append(f"  → {b}为绝位：力量几乎耗尽，事情看似无望。但绝处逢生正是此意。")
        result.append(f"    走到绝境反而是转机的开始。保持信心，不放弃就有希望。")
    elif state == "胎":
        result.append(f"  → {b}为胎位：新的事物正在孕育之中，虽然尚未显现但已经存在。")
        result.append(f"    此时适合暗中谋划、储备力量，不宜过早暴露意图。")
    elif state == "养":
        result.append(f"  → {b}为养位：胎儿在母体中成长，力量在暗处积蓄。")
        result.append(f"    表面平静，内里在养成。耐心等待，不久将有新机出现。")

    return result


# ═══════════════════════════════════════════════════════════════════════════════
# 四课/干支分析 — 增强版
# ═══════════════════════════════════════════════════════════════════════════════

def _analyze_four_lessons(chart, hidden, rels, usage) -> str:
    P = chart.four_pillars
    L = chart.four_lessons
    lines: list[str] = []

    day_stem = P.day.stem
    day_branch = P.day.branch
    stem_wx = STEM_WUXING[day_stem]
    branch_wx = BRANCH_WUXING[day_branch]

    lines.append(f"▸ 日干（占者自身）：{P.day}，五行属{stem_wx}")
    lines.append(f"  日干{'阳' if STEM_YIN_YANG[day_stem] else '阴'}，寄宫{_bname(STEM_LODGE[day_stem])}")

    # 日干旺衰
    stem_strength = get_seasonal_strength(stem_wx, P.month.branch)
    str_meaning = SEASON_STRENGTH_MEANING.get(stem_strength, "")
    lines.append(f"  月令状态：{stem_strength} — {str_meaning}")

    lines.append(f"▸ 日支（所问之事/对方）：{_bname(day_branch)}，五行属{branch_wx}")

    # 干上神详细分析
    gan_yang = L.gan_yang
    gan_yang_wx = BRANCH_WUXING[gan_yang]
    gan_cs = get_chang_sheng_state(day_stem, gan_yang)
    lines.append(f"▸ 干上神（第一课，占者的外在处境）：{_bname(gan_yang)}（{gan_yang_wx}，{gan_cs}之位）")
    if WUXING_KE.get(gan_yang_wx) and WUXING_KE[gan_yang_wx] == stem_wx:
        lines.append(f"  ⚠ 干上神克我（{gan_yang_wx}克{stem_wx}）：外部环境对我不利，有外界压力。须小心应对、不可硬抗。")
    elif WUXING_KE.get(stem_wx) and WUXING_KE[stem_wx] == gan_yang_wx:
        lines.append(f"  ✓ 我克干上神（{stem_wx}克{gan_yang_wx}）：我能掌控外部局面，处于主动地位。")
    elif stem_wx in WUXING_SHENG and WUXING_SHENG[gan_yang_wx] == stem_wx:
        lines.append(f"  ★ 干上神生我（{gan_yang_wx}生{stem_wx}）：外部环境对我有利，有贵人相助之势。")
    elif gan_yang_wx in WUXING_SHENG and WUXING_SHENG[stem_wx] == gan_yang_wx:
        lines.append(f"  → 我生干上神（{stem_wx}生{gan_yang_wx}）：我需要对外部付出较多，消耗自身能量。")

    # 支上神详细分析
    zhi_yang = L.zhi_yang
    zhi_yang_wx = BRANCH_WUXING[zhi_yang]
    zhi_cs = get_chang_sheng_state(day_stem, zhi_yang)
    lines.append(f"▸ 支上神（第三课，事情的外在表现）：{_bname(zhi_yang)}（{zhi_yang_wx}，{zhi_cs}之位）")
    if WUXING_KE.get(zhi_yang_wx) and WUXING_KE[zhi_yang_wx] == branch_wx:
        lines.append(f"  ⚠ 支上神克支（{zhi_yang_wx}克{branch_wx}）：事情所在的环境受压制，外部条件不利。")
    elif branch_wx in WUXING_SHENG and WUXING_SHENG[zhi_yang_wx] == branch_wx:
        lines.append(f"  ✓ 支上神生支（{zhi_yang_wx}生{branch_wx}）：事情本身获得外力支持，环境有利。")

    # 干支关系
    lines.append(f"▸ 干与支（自身与事情）的关系：")
    if WUXING_KE.get(stem_wx) and WUXING_KE[stem_wx] == branch_wx:
        lines.append(f"  我克彼（{stem_wx}克{branch_wx}）：我处于主动地位，能掌控事情发展。利于主动出击。")
    elif WUXING_KE.get(branch_wx) and WUXING_KE[branch_wx] == stem_wx:
        lines.append(f"  彼克我（{branch_wx}克{stem_wx}）：事情/对方对我形成压力，须小心应对。不可轻敌。")
    elif stem_wx in WUXING_SHENG and WUXING_SHENG[stem_wx] == branch_wx:
        lines.append(f"  我生彼（{stem_wx}生{branch_wx}）：我需为此事付出较多，消耗大于收获，宜有心理准备。")
    elif branch_wx in WUXING_SHENG and WUXING_SHENG[branch_wx] == stem_wx:
        lines.append(f"  彼生我（{branch_wx}生{stem_wx}）：事情/对方有利于我，有天然的优势和助力。大吉。")
    else:
        lines.append(f"  干支同气（{stem_wx}与{branch_wx}相同）：我与事情势均力敌，需靠自身努力分出胜负。")

    # 支关系：刑冲合害
    branch_relations = _check_branch_relations(day_branch, [gan_yang, L.gan_yin, zhi_yang, L.zhi_yin,
                                                            chart.three_transmissions.chu_chuan,
                                                            chart.three_transmissions.zhong_chuan,
                                                            chart.three_transmissions.mo_chuan])
    if branch_relations:
        lines.append("▸ 日支与其他关键地支的关系：")
        lines.extend(branch_relations)

    # 干上神与支上神的关系
    if gan_yang != zhi_yang:
        rel_text = _describe_branch_pair(gan_yang, zhi_yang, "干上神", "支上神")
        if rel_text:
            lines.append(f"▸ 干上神与支上神：{rel_text}")

    return "\n".join(lines)


def _check_branch_relations(base: Branch, targets: list[Branch]) -> list[str]:
    """Check 冲/合/刑/害 between a base branch and target branches."""
    result: list[str] = []
    seen = set()
    for t in targets:
        if t == base or t in seen:
            continue
        seen.add(t)
        desc = _describe_branch_pair(base, t, _bname(base), _bname(t))
        if desc:
            result.append(f"  · {desc}")
    return result[:6]  # at most 6 to keep it readable


def _describe_branch_pair(a: Branch, b: Branch, a_label: str, b_label: str) -> str:
    """Describe the relationship between two branches."""
    if CHONG.get(a) == b:
        return f"{a_label}（{_bname(a)}）与{b_label}（{_bname(b)}）相冲：两者对立，主冲突、变动、分离。此冲为{BRANCH_WUXING[a]}冲{BRANCH_WUXING[b]}。"
    if LIU_HE.get(a) == b:
        return f"{a_label}（{_bname(a)}）与{b_label}（{_bname(b)}）六合：两者和谐相合，主合作、配合、关系融洽。大吉。"
    if XING.get(a) == b:
        return f"{a_label}（{_bname(a)}）与{b_label}（{_bname(b)}）相刑：有矛盾冲突、暗中伤害之象，须注意人际关系。"
    if HAI.get(a) == b:
        return f"{a_label}（{_bname(a)}）与{b_label}（{_bname(b)}）相害：表面和谐暗中有害，须防小人暗中使坏。"
    if PO.get(a) == b:
        return f"{a_label}（{_bname(a)}）与{b_label}（{_bname(b)}）相破：易有破损、破坏之事，事情可能中途被打断。"
    # Check 三合
    g_a = get_san_he_group(a)
    g_b = get_san_he_group(b)
    if g_a == g_b and a != b:
        return f"{a_label}（{_bname(a)}）与{b_label}（{_bname(b)}）同在三合局：两者有天然的联系和默契，可以互相借力。"
    return ""


# ═══════════════════════════════════════════════════════════════════════════════
# 贵人/天将分析
# ═══════════════════════════════════════════════════════════════════════════════

def _analyze_nobleman(chart, hidden) -> str:
    lines: list[str] = []
    lines.append(f"▸ 贵人落{_bname(chart.nobleman_earth)}宫，{'顺治（气场顺畅）' if chart.nobleman_direction == '顺' else '逆治（气场有别，或需逆向思维）'}")

    T = chart.three_transmissions
    key_generals = {"青龙", "白虎", "朱雀", "玄武", "螣蛇", "贵人", "六合", "天后"}
    reported = set()

    # Check generals on 三传
    for name, branch in [("初传", T.chu_chuan), ("中传", T.zhong_chuan), ("末传", T.mo_chuan)]:
        for pos in chart.positions:
            if pos.earth_branch == branch and pos.tian_jiang in key_generals:
                if pos.tian_jiang not in reported:
                    meaning = TIAN_JIANG_MEANING.get(pos.tian_jiang, "")
                    lines.append(f"▸ {name}（{_bname(branch)}）临{pos.tian_jiang}：{meaning}")
                    reported.add(pos.tian_jiang)
                    break

    # Check generals on 干上神 and 支上神
    for label, branch in [("干上神", chart.four_lessons.gan_yang), ("支上神", chart.four_lessons.zhi_yang)]:
        for pos in chart.positions:
            if pos.earth_branch == branch and pos.tian_jiang in key_generals:
                if pos.tian_jiang not in reported:
                    meaning = TIAN_JIANG_MEANING.get(pos.tian_jiang, "")
                    lines.append(f"▸ {label}（{_bname(branch)}）临{pos.tian_jiang}：{meaning}")
                    reported.add(pos.tian_jiang)
                    break

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════════════
# 六亲断事
# ═══════════════════════════════════════════════════════════════════════════════

def _analyze_liuqin(chart, hidden, rels, question_type, usage) -> str:
    P = chart.four_pillars
    T = chart.three_transmissions
    lines: list[str] = []

    if question_type == "综合" or not usage:
        lines.append("▸ 未指定具体问题类型，以下为六亲在课传中的一般表现：")
    else:
        lines.append(f"▸ 所问类别：{question_type}")
        lines.append(f"▸ 用神：六亲之「{usage}」")
        lines.append(f"  （{LIUQIN_MEANING.get(usage, '')}）")
    lines.append("")

    # List all six relations in 三传
    for name, branch in [("初传", T.chu_chuan), ("中传", T.zhong_chuan), ("末传", T.mo_chuan)]:
        lq = rels.get(name, "")
        kw_flag = "（空亡 — 此六亲之力虚而不实）" if branch in chart.kong_wang else ""
        cs_state = get_chang_sheng_state(P.day.stem, branch)
        lines.append(f"  {name}（{_bname(branch)}）：六亲「{lq}」— {cs_state}之位 {kw_flag}")

    # 用神详细判断
    if usage:
        found_in = []
        for name in ["初传", "中传", "末传"]:
            if rels.get(name, "") == usage:
                found_in.append(name)

        if found_in:
            if all(chart.three_transmissions.chu_chuan in chart.kong_wang for _ in found_in
                   if _):
                pass  # handled below
            lines.append(f"✅ 用神「{usage}」出现在{'、'.join(found_in)}，所问之事在课传中有明确响应。")

            # Check if 用神 branch is in 空亡
            for name in found_in:
                branch_map = {"初传": T.chu_chuan, "中传": T.zhong_chuan, "末传": T.mo_chuan}
                if name in branch_map and branch_map[name] in chart.kong_wang:
                    lines.append(f"   ⚠ 但{name}逢空亡，用神之力暂时不实。宜等待时机，不宜立即行动。")
        else:
            lines.append(f"⚠ 用神「{usage}」未出现在三传中。")
            lines.append(f"   所问之事在当前课传中不够明显，可能需要更长时间才能显现。")
            lines.append(f"   建议从其他角度入手，或等待更有利的时机再占问。")

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════════════
# 神煞分析
# ═══════════════════════════════════════════════════════════════════════════════

def _analyze_shensha(chart, hidden, question_type) -> str:
    lines: list[str] = []
    shown: dict[str, list[str]] = {}  # shensha_name -> [branch_names]

    # 重点神煞
    priority = {
        "太岁", "岁破", "驿马", "桃花", "天喜", "日德", "日禄", "羊刃",
        "劫煞", "灾煞", "长生", "墓", "天德", "月德", "破碎", "血忌",
        "将星", "华盖", "福星", "天马", "丁马", "孤辰", "寡宿", "亡神",
        "地网", "丧门", "吊客", "闭口", "五鬼", "天医",
    }

    for pos in chart.positions:
        for tag in pos.shensha_tags:
            if tag in priority:
                if tag not in shown:
                    shown[tag] = []
                shown[tag].append(_bname(pos.earth_branch))

    # Print by category
    good_lines = []
    warn_lines = []
    danger_lines = []

    for tag, branches in shown.items():
        meaning = SHENSHA_MEANING.get(tag, "")
        branch_str = "、".join(branches)
        entry = f"▸ 「{tag}」在{branch_str}：{meaning}"
        if tag in {"太岁", "日德", "日禄", "天德", "月德", "福星", "天喜", "将星", "长生", "生气"}:
            good_lines.append(entry)
        elif tag in {"羊刃", "劫煞", "灾煞", "血忌", "破碎", "丧门", "吊客"}:
            danger_lines.append(entry)
        else:
            warn_lines.append(entry)

    if good_lines:
        lines.append("【吉神】")
        lines.extend(good_lines)
    if warn_lines:
        if good_lines:
            lines.append("")
        lines.append("【中性/提示】")
        lines.extend(warn_lines)
    if danger_lines:
        lines.append("")
        lines.append("【凶煞警示】")
        lines.extend(danger_lines)

    # 空亡
    lines.append(f"▸ 空亡在{_bname(chart.kong_wang[0])}、{_bname(chart.kong_wang[1])}：")
    lines.append("  这两个地支所在宫位之事有虚无实、难以落实。重要决策宜避开空亡之宫。")

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════════════
# 综合断语 — 增强版
# ═══════════════════════════════════════════════════════════════════════════════

def _build_overall(chart, hidden, rels, question_type, question_detail, usage) -> str:
    T = chart.three_transmissions
    P = chart.four_pillars
    L = chart.four_lessons
    lines: list[str] = []

    question_label = question_detail if question_detail else question_type
    lines.append(f"╔══════════════════════════════════════╗")
    lines.append(f"║      🔮 大六壬综合断语 🔮          ║")
    lines.append(f"╚══════════════════════════════════════╝")
    lines.append("")
    lines.append(f"所问之事：{question_label}")
    lines.append(f"课体宗门：{T.school_name}" + (f"（{T.sub_school}）" if T.sub_school else ""))
    lines.append("")

    # ── 1. 整体吉凶判断 ──
    danger_count = 0
    good_count = 0
    for name, branch in [("初传", T.chu_chuan), ("中传", T.zhong_chuan), ("末传", T.mo_chuan)]:
        for p in chart.positions:
            if p.earth_branch == branch:
                if p.tian_jiang in ("白虎", "玄武", "螣蛇", "天空"):
                    danger_count += 1
                elif p.tian_jiang in ("青龙", "六合", "太常", "贵人", "天后", "太阴"):
                    good_count += 1
                break

    lines.append("【一、整体态势】")

    # Base on school type
    positive_schools = {"元首", "弹射", "自任", "自信", "井栏射"}
    negative_schools = {"涉害", "无依", "不虞", "冬蛇掩目"}
    neutral_schools = {"重审", "知一", "蒿矢", "虎视", "别责", "八专"}

    if T.school_name in positive_schools:
        lines.append(f"课体「{T.school_name}」总体偏吉，大方向是有利的。")
    elif T.school_name in negative_schools:
        lines.append(f"课体「{T.school_name}」总体偏凶，行事须多加谨慎。")
    else:
        lines.append(f"课体「{T.school_name}」吉凶参半，关键在于自身如何把握。")

    if good_count > danger_count:
        lines.append(f"三传中吉将{good_count}位、凶将{danger_count}位，吉多凶少，形势向好。")
    elif danger_count > good_count:
        lines.append(f"三传中凶将{danger_count}位、吉将{good_count}位，凶多吉少，须谨慎行事。")
    else:
        lines.append(f"三传吉凶将持平，事情利弊参半，结果取决于自身努力和时机把握。")

    # ── 2. 用神判断 ──
    if usage:
        found_in = []
        for name, branch in [("初传", T.chu_chuan), ("中传", T.zhong_chuan), ("末传", T.mo_chuan)]:
            if rels.get(name, "") == usage:
                found_in.append((name, branch))

        lines.append("")
        lines.append("【二、用神分析】")
        if found_in:
            for name, branch in found_in:
                cs = get_chang_sheng_state(P.day.stem, branch)
                strength = get_seasonal_strength(BRANCH_WUXING[branch], P.month.branch)
                kw_flag = "（空亡）" if branch in chart.kong_wang else ""
                lines.append(f"用神「{usage}」在{name}（{_bname(branch)}，{cs}之位，{strength}气）{kw_flag}")
                if strength in ("旺", "相"):
                    lines.append(f"→ 用神当令有力，所问之事根基扎实，成功希望较大。")
                elif strength in ("囚", "死"):
                    lines.append(f"→ 用神气弱，所问之事当前时机不佳，需要更多时间和条件。")
                if branch in chart.kong_wang:
                    lines.append(f"→ 但用神逢空亡，事情暂时虚浮不实。建议等待出旬后再行动。")
        else:
            lines.append(f"用神「{usage}」未在三传中出现。")
            lines.append(f"→ 所问之事在当前时机尚不成熟，课传中未见明确响应。")
            lines.append(f"→ 建议等待更合适的时机，或换个角度思考问题。")

    # ── 3. 干支关系 ──
    lines.append("")
    lines.append("【三、自身与事情的关系】")
    stem_wx = STEM_WUXING[P.day.stem]
    branch_wx = BRANCH_WUXING[P.day.branch]
    gan_strength = get_seasonal_strength(stem_wx, P.month.branch)
    zhi_strength = get_seasonal_strength(branch_wx, P.month.branch)

    if WUXING_KE.get(stem_wx) and WUXING_KE[stem_wx] == branch_wx:
        power_text = "你有主动权" if gan_strength in ("旺", "相") else "虽处克彼之位但自身力量不足"
        lines.append(f"日干（你）五行{stem_wx}{gan_strength}气，日支五行{branch_wx}{zhi_strength}气。{stem_wx}克{branch_wx}，{power_text}。")
    elif WUXING_KE.get(branch_wx) and WUXING_KE[branch_wx] == stem_wx:
        lines.append(f"日干（你）五行{stem_wx}{gan_strength}气，日支五行{branch_wx}{zhi_strength}气。{branch_wx}克{stem_wx}，事情/对方对你有压力。建议以柔克刚。")
    elif stem_wx in WUXING_SHENG and WUXING_SHENG[stem_wx] == branch_wx:
        lines.append(f"日干（你）五行{stem_wx}{gan_strength}气，日支五行{branch_wx}{zhi_strength}气。{stem_wx}生{branch_wx}，你需要为此事付出较多精力。")
    elif branch_wx in WUXING_SHENG and WUXING_SHENG[branch_wx] == stem_wx:
        lines.append(f"日干（你）五行{stem_wx}{gan_strength}气，日支五行{branch_wx}{zhi_strength}气。{branch_wx}生{stem_wx}，事情对你有天然的助力！大吉。")

    # ── 4. 三传趋势 ──
    lines.append("")
    lines.append("【四、事情发展趋势】")
    chu_cs = get_chang_sheng_state(P.day.stem, T.chu_chuan)
    zhong_cs = get_chang_sheng_state(P.day.stem, T.zhong_chuan)
    mo_cs = get_chang_sheng_state(P.day.stem, T.mo_chuan)

    lines.append(f"初传（{_bname(T.chu_chuan)}，{chu_cs}）→ 中传（{_bname(T.zhong_chuan)}，{zhong_cs}）→ 末传（{_bname(T.mo_chuan)}，{mo_cs}）")

    # Analyze progression
    good_states = {"长生", "冠带", "临官", "帝旺"}
    bad_states = {"病", "死", "绝", "墓"}
    mid_states = {"沐浴", "衰", "胎", "养"}

    if mo_cs in good_states:
        lines.append(f"末传在{mo_cs}之位，事情最终走向是好的，结局可期。")
    elif mo_cs in bad_states:
        lines.append(f"末传在{mo_cs}之位，事情结局不太理想。但{mo_cs}也意味着新一轮循环即将开始。")
    else:
        lines.append(f"末传在{mo_cs}之位，事情的结局尚需时日明朗，保持耐心。")

    if chu_cs in good_states and mo_cs in good_states:
        lines.append("事情从开始到结局均为吉，一路向好，值得全力以赴。")
    elif chu_cs in good_states and mo_cs in bad_states:
        lines.append("事情开局良好但结局不佳，有「虎头蛇尾」之象。宜在中期调整策略。")
    elif chu_cs in bad_states and mo_cs in good_states:
        lines.append("事情开端困难但结局光明，有「先苦后甜」之象。坚持下去就有转机。")
    elif chu_cs in bad_states and mo_cs in bad_states:
        lines.append("事情从开始到结局均不理想。建议降低期望或考虑换个方向。")

    # ── 5. 关键神煞影响 ──
    lines.append("")
    lines.append("【五、关键神煞提示】")
    has_key_sha = False
    for pos in chart.positions:
        tags = set(pos.shensha_tags)
        if "驿马" in tags:
            lines.append(f"→ 驿马出现在{_bname(pos.earth_branch)}：动象明显，宜出行、变动、跳槽、远行。不动反而不利。")
            has_key_sha = True
        if "桃花" in tags:
            lines.append(f"→ 桃花出现在{_bname(pos.earth_branch)}：人缘佳、感情有机遇。但也须防烂桃花。")
            has_key_sha = True
        if ("太岁" in tags and not has_key_sha):
            lines.append(f"→ 太岁临身：得大势加持，年内做事有贵人相助。")
            has_key_sha = True
        if "墓" in tags:
            lines.append(f"→ 墓在{_bname(pos.earth_branch)}：有困顿停滞之象。需耐心等待，出墓之日方能畅通。")
            has_key_sha = True

    # ── 6. 行动建议 ──
    lines.append("")
    lines.append("【六、行动建议】")

    # Determine timing based on 长生 state
    if chu_cs in good_states and T.chu_chuan not in chart.kong_wang:
        lines.append("· 当前时机较为有利，建议尽快行动，不要拖延。")
    elif T.chu_chuan in chart.kong_wang:
        lines.append(f"· 初传逢空亡，目前不宜行动。建议等待约10天（出旬）后再做决定。")
    elif chu_cs in {"墓", "绝", "死"}:
        lines.append("· 当前处于低谷期，不宜强行推动。养精蓄锐、等待转机是最好的策略。")
    elif chu_cs in {"胎", "养"}:
        lines.append("· 事情尚在孕育阶段，不宜急于求成。暗中准备、积蓄力量为上。")
    else:
        lines.append("· 建议稳步推进，边走边看，随机应变。")

    # Specific advice based on question type
    advice_map = {
        "事业": "· 事业之事，建议关注{mo_cs}所在的{mo_branch}宫所临天将和神煞，那将是最终的职业走向信号。",
        "财运": "· 求财之事，须看妻财爻是否得时、得地。若妻财逢空亡或墓绝，短期内难有大财。",
        "感情": "· 感情之事，需看干支关系。若干支相生相合则吉，相冲相克则多有波折。",
        "健康": "· 健康之事，子孙爻为医药星。若子孙爻旺相，求医有效；若逢空亡，需多方诊治。",
        "考试": "· 考试之事，父母爻为文书星。父母爻临官旺相则利于考试，若逢空亡须加倍努力。",
    }
    if question_type in advice_map:
        lines.append(advice_map[question_type].format(
            mo_cs=mo_cs, mo_branch=_bname(T.mo_chuan)))

    lines.append("")
    lines.append("※ 以上解读为大六壬课传分析的参考意见。术数精微，实际断课需结合求占者具体情况综合分析。")
    lines.append("※ 课象所示仅为趋势和可能，最终结果仍取决于个人的选择和行动。")

    return "\n".join(lines)
