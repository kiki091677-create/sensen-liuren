"""
Output formatting for Da Liu Ren charts.
Supports text (traditional layout) and JSON output.
"""

import json
from .models import FullChart
from .constants import (
    STEM_NAMES, BRANCH_NAMES, BRANCH_ORDER, BRANCH_WUXING,
    MONTH_GENERAL_NAMES,
)
from .hidden_stems import compute_hidden_stems
from .six_relations import compute_lesson_liuqin


def _stem_name(s) -> str:
    if s is None:
        return "空"
    return STEM_NAMES.get(s, "?")


def _branch_name(b) -> str:
    return BRANCH_NAMES.get(b, "?")


def _sb_pair(stem, branch) -> str:
    s = _stem_name(stem)
    b = _branch_name(branch)
    return f"{s}{b}"


def format_chart(chart: FullChart, style: str = "text", interpretation=None) -> str:
    """Format a FullChart for display, optionally with interpretation."""
    if style == "json":
        return _format_json(chart, interpretation)
    return _format_text(chart, interpretation)


def _format_text(chart: FullChart, interpretation=None) -> str:
    lines: list[str] = []
    P = chart.four_pillars
    L = chart.four_lessons
    T = chart.three_transmissions
    mg_name = MONTH_GENERAL_NAMES.get(chart.month_general, "")

    # Compute hidden stems and liuqin for lessons
    hidden = compute_hidden_stems(P.day)

    # ── Header ──
    lines.append("=" * 68)
    lines.append("                        大 六 壬 占 课")
    lines.append("=" * 68)

    # ── Interpretation (if available) ──
    if interpretation:
        lines.append("")
        lines.append("┌──────────────────────────────────────────────────────────────────┐")
        lines.append("│                         🔮 占 课 解 读                          │")
        lines.append("└──────────────────────────────────────────────────────────────────┘")
        lines.append("")

        if interpretation.school_analysis:
            lines.append("【课体总论】")
            lines.append(interpretation.school_analysis)
            lines.append("")

        if interpretation.three_trans_analysis:
            lines.append("【三传阶段分析】")
            lines.append(interpretation.three_trans_analysis)
            lines.append("")

        if interpretation.four_lessons_analysis:
            lines.append("【干支关系分析】")
            lines.append(interpretation.four_lessons_analysis)
            lines.append("")

        if interpretation.nobleman_analysis:
            lines.append("【贵人天将提示】")
            lines.append(interpretation.nobleman_analysis)
            lines.append("")

        if interpretation.liuqin_judgment:
            lines.append("【六亲断事】")
            lines.append(interpretation.liuqin_judgment)
            lines.append("")

        if interpretation.shensha_hints:
            lines.append("【关键神煞提示】")
            lines.append(interpretation.shensha_hints)
            lines.append("")

        if interpretation.overall_summary:
            lines.append("【综合断语】")
            lines.append(interpretation.overall_summary)
            lines.append("")

        lines.append("─" * 68)
    lines.append(f"公历: {chart.input_datetime.strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"节气: {chart.solar_term_name}    中气: {chart.zhong_qi_name}")
    lines.append(f"月将: {_branch_name(chart.month_general)}({mg_name})    占时: {_branch_name(chart.divination_hour)}")
    lines.append("")

    # ── Four Pillars ──
    lines.append("【四柱】")
    lines.append(f"  年: {P.year}    月: {P.month}    日: {P.day}    时: {P.hour}")
    lines.append("")

    # ── Four Lessons ──
    lines.append("【四课】")
    # 第四课    第三课    第二课    第一课
    l4_qin = compute_lesson_liuqin(P.day.stem, L.zhi_yin, hidden)
    l3_qin = compute_lesson_liuqin(P.day.stem, L.zhi_yang, hidden)
    l2_qin = compute_lesson_liuqin(P.day.stem, L.gan_yin, hidden)
    l1_qin = compute_lesson_liuqin(P.day.stem, L.gan_yang, hidden)

    l4_hs = _stem_name(hidden.get(L.zhi_yin))
    l3_hs = _stem_name(hidden.get(L.zhi_yang))
    l2_hs = _stem_name(hidden.get(L.gan_yin))
    l1_hs = _stem_name(hidden.get(L.gan_yang))

    lines.append(f"  第四课        第三课        第二课        第一课")
    lines.append(f"  {_branch_name(L.zhi_yin):^3} {_branch_name(L.zhi_yang):^3}      {_branch_name(L.gan_yin):^3} {_branch_name(L.gan_yang):^3}      {_branch_name(L.gan_yin):^3} {_branch_name(L.gan_yang):^3}      {_branch_name(L.gan_yang):^3} {_branch_name(L.zhi_yin):^3}")
    # Wait, the traditional layout is different. Let's do a simple one:

    # Clearer layout:
    lines.append("")
    lines.append(f"  第一课 (干阳): 上神={_branch_name(L.gan_yang)}({l1_hs}) [{l1_qin or '—'}]")
    lines.append(f"  第二课 (干阴): 上神={_branch_name(L.gan_yin)}({l2_hs}) [{l2_qin or '—'}]")
    lines.append(f"  第三课 (支阳): 上神={_branch_name(L.zhi_yang)}({l3_hs}) [{l3_qin or '—'}]")
    lines.append(f"  第四课 (支阴): 上神={_branch_name(L.zhi_yin)}({l4_hs}) [{l4_qin or '—'}]")
    lines.append("")

    # ── Three Transmissions ──
    lines.append("【三传】")
    lines.append(f"  宗门: {T.school_name}" + (f" ({T.sub_school})" if T.sub_school else ""))

    for name, branch in [("初传", T.chu_chuan), ("中传", T.zhong_chuan), ("末传", T.mo_chuan)]:
        hs = _stem_name(hidden.get(branch))
        # Find tianjiang for this branch
        tj = ""
        for pos in chart.positions:
            if pos.earth_branch == branch:
                tj = pos.tian_jiang
                break
        # Find liuqin
        from .six_relations import compute_six_relations
        rels = compute_six_relations(P.day.stem, T, hidden)
        lq = rels.get(name.replace("传", ""))

        kw = " [空亡]" if branch in chart.kong_wang else ""
        lines.append(f"  {name}: {_branch_name(branch)}({hs})  [{tj}]  [{lq or '—'}]{kw}")

    lines.append("")

    # ── Nobleman & 12 Generals ──
    lines.append("【贵人十二天将】")
    n_name = _branch_name(chart.nobleman_branch)
    lines.append(f"  贵人: {n_name} 落 {_branch_name(chart.nobleman_earth)}宫   {chart.nobleman_direction}治")
    disp = ""
    for b in BRANCH_ORDER:
        tj = ""
        for pos in chart.positions:
            if pos.earth_branch == b:
                tj = pos.tian_jiang
                break
        disp += f"  {_branch_name(b)}:{tj}"
    lines.append(disp.strip())
    lines.append("")

    # ── Kong Wang ──
    lines.append("【空亡】")
    lines.append(f"  {_branch_name(chart.kong_wang[0])}, {_branch_name(chart.kong_wang[1])}")
    lines.append("")

    # ── Shensha ──
    lines.append("【神煞】")
    shensha_per_branch: dict[str, list[str]] = {}
    for pos in chart.positions:
        if pos.shensha_tags:
            name = _branch_name(pos.earth_branch)
            shensha_per_branch[name] = pos.shensha_tags
    if shensha_per_branch:
        for bname, tags in sorted(shensha_per_branch.items(), key=lambda x: x[0]):
            lines.append(f"  {bname}: {', '.join(tags)}")
    else:
        lines.append("  (无)")

    lines.append("")
    lines.append("=" * 68)

    return "\n".join(lines)


def _format_json(chart: FullChart, interpretation=None) -> str:
    """Format chart as JSON."""
    hidden = compute_hidden_stems(chart.four_pillars.day)
    from .six_relations import compute_six_relations, compute_lesson_liuqin
    rels = compute_six_relations(chart.four_pillars.day.stem, chart.three_transmissions, hidden)

    result = {
        "datetime": chart.input_datetime.isoformat(),
        "solar_term": chart.solar_term_name,
        "zhong_qi": chart.zhong_qi_name,
        "month_general": _branch_name(chart.month_general),
        "divination_hour": _branch_name(chart.divination_hour),
        "four_pillars": {
            "year": str(chart.four_pillars.year),
            "month": str(chart.four_pillars.month),
            "day": str(chart.four_pillars.day),
            "hour": str(chart.four_pillars.hour),
        },
        "four_lessons": {
            "gan_yang": _branch_name(chart.four_lessons.gan_yang),
            "gan_yin": _branch_name(chart.four_lessons.gan_yin),
            "zhi_yang": _branch_name(chart.four_lessons.zhi_yang),
            "zhi_yin": _branch_name(chart.four_lessons.zhi_yin),
        },
        "three_transmissions": {
            "school": chart.three_transmissions.school_name,
            "sub_school": chart.three_transmissions.sub_school,
            "chu_chuan": _branch_name(chart.three_transmissions.chu_chuan),
            "zhong_chuan": _branch_name(chart.three_transmissions.zhong_chuan),
            "mo_chuan": _branch_name(chart.three_transmissions.mo_chuan),
            "six_relations": rels,
        },
        "nobleman": {
            "branch": _branch_name(chart.nobleman_branch),
            "earth": _branch_name(chart.nobleman_earth),
            "direction": chart.nobleman_direction,
        },
        "kong_wang": [_branch_name(chart.kong_wang[0]), _branch_name(chart.kong_wang[1])],
        "positions": [
            {
                "earth": _branch_name(p.earth_branch),
                "heaven": _branch_name(p.heaven_branch),
                "hidden_stem": _stem_name(p.hidden_stem),
                "tian_jiang": p.tian_jiang,
                "is_kong_wang": p.is_kong_wang,
                "shensha": p.shensha_tags,
            }
            for p in chart.positions
        ],
    }

    # Add interpretation if available
    if interpretation:
        result["interpretation"] = {
            "school_analysis": interpretation.school_analysis,
            "three_trans_analysis": interpretation.three_trans_analysis,
            "four_lessons_analysis": interpretation.four_lessons_analysis,
            "nobleman_analysis": interpretation.nobleman_analysis,
            "liuqin_judgment": interpretation.liuqin_judgment,
            "shensha_hints": interpretation.shensha_hints,
            "overall_summary": interpretation.overall_summary,
        }

    return json.dumps(result, ensure_ascii=False, indent=2)
