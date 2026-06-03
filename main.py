"""
Forex Trade Analytics Engine
=============================
Entry point. Runs the full analytics pipeline on either:
  - Live PostgreSQL data (via DB_URL environment variable)
  - Generated sample data (default, no DB required)

Usage:
    python main.py                     # Run with sample data
    python main.py --db                # Run with PostgreSQL
    python main.py --export reports/   # Export CSV + JSON to folder
"""

import argparse
import os
import sys
from pathlib import Path

# Allow imports from src/
sys.path.insert(0, str(Path(__file__).parent / "src"))

from analytics import build_dataframe
from reports import (
    print_summary,
    print_strategy_breakdown,
    print_monthly,
    export_to_csv,
    export_summary_json,
)
from sample_data import generate_trades


def run_with_sample_data(export_dir: str = None):
    print("\n[INFO] Running with generated sample data (100 trades).")
    raw_trades = generate_trades(n=100)
    df = build_dataframe(raw_trades)

    print_summary(df)
    print_strategy_breakdown(df)
    print_monthly(df)

    if export_dir:
        Path(export_dir).mkdir(parents=True, exist_ok=True)
        export_to_csv(df, f"{export_dir}/trade_log.csv")
        export_summary_json(df, f"{export_dir}/summary.json")


def run_with_database(db_url: str, export_dir: str = None):
    from trade_journal import TradeJournal

    print(f"\n[INFO] Connecting to database...")
    with TradeJournal(db_url) as journal:
        journal.initialise()
        raw_trades = journal.fetch_all()

    if not raw_trades:
        print("[WARNING] No trades found in database.")
        return

    print(f"[INFO] Loaded {len(raw_trades)} trades from database.")
    df = build_dataframe(raw_trades)

    print_summary(df)
    print_strategy_breakdown(df)
    print_monthly(df)

    if export_dir:
        Path(export_dir).mkdir(parents=True, exist_ok=True)
        export_to_csv(df, f"{export_dir}/trade_log.csv")
        export_summary_json(df, f"{export_dir}/summary.json")


def main():
    parser = argparse.ArgumentParser(
        description="Forex Trade Analytics Engine"
    )
    parser.add_argument(
        "--db", action="store_true",
        help="Use PostgreSQL database instead of sample data."
    )
    parser.add_argument(
        "--export", metavar="DIR", default=None,
        help="Export CSV and JSON reports to specified directory."
    )
    args = parser.parse_args()

    if args.db:
        db_url = os.environ.get("DB_URL")
        if not db_url:
            print("[ERROR] DB_URL environment variable not set.")
            print("  Example: export DB_URL=postgresql://user:pass@localhost:5432/trades")
            sys.exit(1)
        run_with_database(db_url, export_dir=args.export)
    else:
        run_with_sample_data(export_dir=args.export)


if __name__ == "__main__":
    main()
