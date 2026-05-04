"""
Da Liu Ren (大六壬) — Chinese divination calculation tool.

Usage:
    from daliuren import calculate, format_chart
    from datetime import datetime

    chart = calculate(datetime(2024, 3, 15, 9, 30))
    print(format_chart(chart))
"""

from .chart import calculate_chart
from .formatter import format_chart

# Convenience alias
calculate = calculate_chart

__version__ = "0.1.0"
