"""
Da Liu Ren (大六壬) — Web Interface via Gradio.

Usage:
    python web.py              # local only: http://127.0.0.1:7860
    python web.py --share      # create public shareable link
"""

import argparse
from datetime import datetime, date, time

_HTML = """
<div style="font-family: 'Microsoft YaHei', 'SimHei', monospace; font-size: 14px; line-height: 1.8; padding: 10px;">

<div style="text-align: center; font-size: 22px; font-weight: bold; margin-bottom: 10px;">
大 六 壬 占 课
</div>

<div style="background: #1a1a2e; color: #e0e0e0; padding: 15px; border-radius: 8px;">
<div><b>公历:</b> {datetime}</div>
<div><b>节气:</b> {solar_term}　　<b>中气:</b> {zhong_qi}</div>
<div><b>月将:</b> {month_general}({mg_name})　　<b>占时:</b> {div_hour}</div>
</div>

<br>
<div style="background: #16213e; color: #e0e0e0; padding: 15px; border-radius: 8px;">
<b>【四柱】</b><br>
　年: {year_pillar}　　月: {month_pillar}　　日: {day_pillar}　　时: {hour_pillar}
</div>

<br>
<div style="background: #0f3460; color: #e0e0e0; padding: 15px; border-radius: 8px;">
<b>【四课】</b><br>
　第一课 (干阳): 上神 = <b>{l1_branch}({l1_stem})</b>  [{l1_qin}]<br>
　第二课 (干阴): 上神 = <b>{l2_branch}({l2_stem})</b>  [{l2_qin}]<br>
　第三课 (支阳): 上神 = <b>{l3_branch}({l3_stem})</b>  [{l3_qin}]<br>
　第四课 (支阴): 上神 = <b>{l4_branch}({l4_stem})</b>  [{l4_qin}]
</div>

<br>
<div style="background: #533483; color: #e0e0e0; padding: 15px; border-radius: 8px;">
<b>【三传】</b>　<span style="color: #ffd700;">宗门: {school}</span><br>
　<b>初传:</b> {c_branch}({c_stem})　[{c_jiang}]　[{c_qin}]{c_kw}<br>
　<b>中传:</b> {z_branch}({z_stem})　[{z_jiang}]　[{z_qin}]{z_kw}<br>
　<b>末传:</b> {m_branch}({m_stem})　[{m_jiang}]　[{m_qin}]{m_kw}
</div>

<br>
<div style="background: #1a1a2e; color: #e0e0e0; padding: 15px; border-radius: 8px;">
<b>【贵人十二天将】</b><br>
　贵人: {n_branch} 落 <b>{n_earth}</b> 宫　　<span style="color: {'#4caf50' if n_dir == '顺' else '#ff5722'};">{n_dir}治</span><br>
　{generals}
</div>

<br>
<div style="background: #16213e; color: #ff5252; padding: 15px; border-radius: 8px;">
<b>【空亡】</b>　{kw1}, {kw2}
</div>

<br>
<div style="background: #0f3460; color: #e0e0e0; padding: 15px; border-radius: 8px;">
<b>【神煞】</b><br>
　{shensha}
</div>

</div>
"""


def _build_html(chart) -> str:
    from daliuren.constants import STEM_NAMES, BRANCH_NAMES, BRANCH_ORDER, MONTH_GENERAL_NAMES
    from daliuren.hidden_stems import compute_hidden_stems
    from daliuren.six_relations import compute_six_relations, compute_lesson_liuqin

    P = chart.four_pillars
    L = chart.four_lessons
    T = chart.three_transmissions
    hidden = compute_hidden_stems(P.day)

    def sname(s):
        return STEM_NAMES.get(s, "?") if s else "空"
    def bname(b):
        return BRANCH_NAMES.get(b, "?")

    mg_name = MONTH_GENERAL_NAMES.get(chart.month_general, "")

    l1_qin = compute_lesson_liuqin(P.day.stem, L.gan_yang, hidden) or "—"
    l2_qin = compute_lesson_liuqin(P.day.stem, L.gan_yin, hidden) or "—"
    l3_qin = compute_lesson_liuqin(P.day.stem, L.zhi_yang, hidden) or "—"
    l4_qin = compute_lesson_liuqin(P.day.stem, L.zhi_yin, hidden) or "—"

    rels = compute_six_relations(P.day.stem, T, hidden)

    def get_jiang(branch):
        for p in chart.positions:
            if p.earth_branch == branch:
                return p.tian_jiang
        return ""

    # 天将分布
    gen_lines = []
    for b in BRANCH_ORDER:
        tj = get_jiang(b)
        gen_lines.append(f"{bname(b)}:{tj}")
    gen_text = "　".join(gen_lines)

    # 神煞
    shen_lines = []
    for p in chart.positions:
        if p.shensha_tags:
            shen_lines.append(f"<b>{bname(p.earth_branch)}</b>: {', '.join(p.shensha_tags)}")
    shen_text = "<br>　".join(shen_lines) if shen_lines else "（无）"

    return _HTML.format(
        datetime=chart.input_datetime.strftime("%Y-%m-%d %H:%M"),
        solar_term=chart.solar_term_name,
        zhong_qi=chart.zhong_qi_name,
        month_general=bname(chart.month_general),
        mg_name=mg_name,
        div_hour=bname(chart.divination_hour),
        year_pillar=str(P.year),
        month_pillar=str(P.month),
        day_pillar=str(P.day),
        hour_pillar=str(P.hour),
        l1_branch=bname(L.gan_yang), l1_stem=sname(hidden.get(L.gan_yang)), l1_qin=l1_qin,
        l2_branch=bname(L.gan_yin), l2_stem=sname(hidden.get(L.gan_yin)), l2_qin=l2_qin,
        l3_branch=bname(L.zhi_yang), l3_stem=sname(hidden.get(L.zhi_yang)), l3_qin=l3_qin,
        l4_branch=bname(L.zhi_yin), l4_stem=sname(hidden.get(L.zhi_yin)), l4_qin=l4_qin,
        school=T.school_name + (f" ({T.sub_school})" if T.sub_school else ""),
        c_branch=bname(T.chu_chuan), c_stem=sname(hidden.get(T.chu_chuan)),
        c_jiang=get_jiang(T.chu_chuan), c_qin=rels.get("初传", "—") or "—",
        c_kw=" [空亡]" if T.chu_chuan in chart.kong_wang else "",
        z_branch=bname(T.zhong_chuan), z_stem=sname(hidden.get(T.zhong_chuan)),
        z_jiang=get_jiang(T.zhong_chuan), z_qin=rels.get("中传", "—") or "—",
        z_kw=" [空亡]" if T.zhong_chuan in chart.kong_wang else "",
        m_branch=bname(T.mo_chuan), m_stem=sname(hidden.get(T.mo_chuan)),
        m_jiang=get_jiang(T.mo_chuan), m_qin=rels.get("末传", "—") or "—",
        m_kw=" [空亡]" if T.mo_chuan in chart.kong_wang else "",
        n_branch=bname(chart.nobleman_branch),
        n_earth=bname(chart.nobleman_earth),
        n_dir=chart.nobleman_direction,
        generals=gen_text,
        kw1=bname(chart.kong_wang[0]),
        kw2=bname(chart.kong_wang[1]),
        shensha=shen_text,
    )


def calculate_liuren(date_str: str, time_str: str) -> str:
    """Calculate a Da Liu Ren chart and return formatted HTML."""
    if not date_str or not time_str:
        return "<div style='padding:40px;text-align:center;color:#999;'>请选择日期和时间，然后点击「开始排盘」</div>"
    try:
        dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
    except ValueError:
        return "<div style='color:red;'>日期或时间格式错误</div>"

    from daliuren.chart import calculate_chart
    chart = calculate_chart(dt)
    return _build_html(chart)


def main():
    parser = argparse.ArgumentParser(description="大六壬 Web 界面")
    parser.add_argument("--port", type=int, default=7860, help="本地端口 (默认 7860)")
    parser.add_argument("--share", action="store_true",
                        help="生成公开分享链接 (通过 Gradio)")
    args = parser.parse_args()

    # Check if Gradio is installed
    try:
        import gradio as gr
    except ImportError:
        print("需要安装 Gradio: pip install gradio")
        print("然后重新运行: python web.py [--share]")
        return

    today = datetime.now().strftime("%Y-%m-%d")
    now_time = datetime.now().strftime("%H:%M")

    demo = gr.Interface(
        fn=calculate_liuren,
        inputs=[
            gr.Textbox(label="日期 (YYYY-MM-DD)", value=today),
            gr.Textbox(label="时间 (HH:MM)", value=now_time),
        ],
        outputs=gr.HTML(label="排盘结果"),
        title="大六壬占课排盘",
        description="""
        ## 大六壬 (Da Liu Ren) 占课排盘工具
        输入公历日期和时间，自动排出完整的天地盘、四课、三传、贵人天将、六亲、遁干、空亡、神煞。
        """,
        theme="soft",
        allow_flagging="never",
    )

    print(f"\n  大六壬 Web 界面启动...")
    print(f"  本地访问: http://127.0.0.1:{args.port}")
    if args.share:
        print("  正在生成公开分享链接...")
    print()

    demo.launch(server_port=args.port, share=args.share, show_error=True)


if __name__ == "__main__":
    main()
