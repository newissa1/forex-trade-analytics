"""
Report Generator
================
Formats and outputs performance reports to the console or CSV.
"""

import csv
import json
from pathlib import Path
from datetime import datetime
import pandas as pd

from analytics import (
    performance_summary,
    strategy_breakdown,
    monthly_performance,
    cumulative_pnl,
    drawdown_series,
)


def print_summary(df: pd.DataFrame) -> None:
    """Print a formatted performance summary to stdout."""
    summary = performance_summary(df)
    if "error" in summary:
        print(f"\n[ERROR] {summary['error']}")
        return

    width = 44
    print("\n" + "=" * width)
    print("  TRADE PERFORMANCE REPORT")
    print(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * width)

    sections = {
        "OVERVIEW": [
            ("Total trades",       summary["total_trades"]),
            ("Winners / Losers",   f"{summary['winners']} / {summary['losers']}"),
            ("Win rate",           summary["win_rate"]),
        ],
        "PnL": [
            ("Total PnL",          summary["total_pnl"]),
            ("Avg PnL per trade",  summary["avg_pnl_per_trade"]),
            ("Best trade",         summary["best_trade"]),
            ("Worst trade",        summary["worst_trade"]),
        ],
        "RISK": [
            ("Max drawdown",       summary["max_drawdown"]),
            ("Max drawdown %",     summary["max_drawdown_pct"]),
            ("Profit factor",      summary["profit_factor"]),
            ("Expectancy",         summary["expectancy"]),
            ("Risk/Reward ratio",  summary["risk_reward_ratio"]),
            ("Sharpe ratio",       summary["sharpe_ratio"]),
        ],
        "ACTIVITY": [
            ("Avg duration (min)", summary["avg_duration_min"]),
            ("Instruments",        ", ".join(summary["instruments_traded"])),
            ("Strategies",         ", ".join(summary["strategies_used"])),
        ],
    }

    for section, items in sections.items():
        print(f"\n  {section}")
        print("  " + "-" * (width - 2))
        for label, value in items:
            print(f"  {label:<22} {value}")

    print("\n" + "=" * width + "\n")


def print_strategy_breakdown(df: pd.DataFrame) -> None:
    """Print per-strategy breakdown to stdout."""
    breakdown = strategy_breakdown(df)
    print("\nSTRATEGY BREAKDOWN")
    print(breakdown.to_string(index=False))
    print()


def print_monthly(df: pd.DataFrame) -> None:
    """Print monthly performance table to stdout."""
    monthly = monthly_performance(df)
    monthly["win_rate"] = (monthly["win_rate"] * 100).round(1).astype(str) + "%"
    print("\nMONTHLY PERFORMANCE")
    print(monthly.to_string(index=False))
    print()


def export_to_csv(df: pd.DataFrame, output_path: str) -> None:
    """Export full trade log with computed metrics to CSV."""
    export_df = df.copy()
    export_df["cumulative_pnl"] = cumulative_pnl(df)
    export_df["drawdown"]       = drawdown_series(df)
    export_df.to_csv(output_path, index=False)
    print(f"Exported {len(export_df)} trades to {output_path}")


def export_summary_json(df: pd.DataFrame, output_path: str) -> None:
    """Export performance summary to JSON."""
    summary = performance_summary(df)
    with open(output_path, "w") as f:
        json.dump(summary, f, indent=2, default=str)
    print(f"Summary exported to {output_path}")
