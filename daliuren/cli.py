"""
CLI entry point for the Da Liu Ren calculator with interpretation.
Usage: python -m daliuren.cli -d 2024-03-15 -t 09:30 -q 事业
"""

import argparse
from datetime import datetime


def main():
    parser = argparse.ArgumentParser(
        description="大六壬 (Da Liu Ren) Divination Calculator with Interpretation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m daliuren.cli -d 2024-06-01 -t 10:30
  python -m daliuren.cli -d 2024-06-01 -t 10:30 -q 事业
  python -m daliuren.cli -d 2024-06-01 -t 10:30 -q 财运 -m "投资能赚钱吗"
  python -m daliuren.cli -d 2024-06-01  (defaults to noon)

Questions: 综合, 事业, 财运, 感情, 婚姻, 健康, 疾病, 考试, 学业, 出行, 合作, 竞争, 子女, 官运, 生意
""",
    )
    parser.add_argument("--date", "-d", required=True,
                        help="Date in YYYY-MM-DD format")
    parser.add_argument("--time", "-t", default="12:00",
                        help="Time in HH:MM format (24-hour), default: 12:00")
    parser.add_argument("--question", "-q", default="综合",
                        help="Question type (事业/财运/感情/健康/考试/出行/合作/子女 etc.), default: 综合")
    parser.add_argument("--message", "-m", default="",
                        help="Specific question detail (e.g., '能升职吗')")
    parser.add_argument("--output", "-o", choices=["text", "json"], default="text",
                        help="Output format, default: text")
    parser.add_argument("--no-cache", action="store_true",
                        help="Force recomputation of solar terms")

    args = parser.parse_args()

    try:
        dt = datetime.strptime(f"{args.date} {args.time}", "%Y-%m-%d %H:%M")
    except ValueError as e:
        parser.error(f"Invalid date/time: {e}")

    from .chart import calculate_chart
    from .formatter import format_chart
    from .interpretation import interpret

    chart = calculate_chart(dt)
    interp = interpret(chart, args.question, args.message)

    output = format_chart(chart, style=args.output, interpretation=interp)
    print(output)


if __name__ == "__main__":
    main()
