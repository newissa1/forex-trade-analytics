"""
Sample Data Generator
=====================
Generates realistic synthetic Forex and crypto trade data for
demonstration and testing without requiring a live database.
"""

import random
from datetime import datetime, timedelta, timezone
from trade_journal import Trade


INSTRUMENTS = ["EURUSD", "GBPUSD", "USDJPY", "XAUUSD", "BTCUSD", "ETHUSD"]
STRATEGIES  = ["ICT_Silver_Bullet", "Asian_Range_Break", "OB_Retest", "FVG_Fill"]

BASE_PRICES = {
    "EURUSD": 1.0850,
    "GBPUSD": 1.2700,
    "USDJPY": 149.50,
    "XAUUSD": 2310.00,
    "BTCUSD": 67500.00,
    "ETHUSD": 3200.00,
}

VOLATILITY = {
    "EURUSD": 0.0015,
    "GBPUSD": 0.0020,
    "USDJPY": 0.30,
    "XAUUSD": 8.00,
    "BTCUSD": 800.00,
    "ETHUSD": 80.00,
}


def generate_trades(n: int = 100, seed: int = 42) -> list[dict]:
    """
    Generate n synthetic trade records as dicts.
    Uses a fixed seed for reproducibility.
    """
    random.seed(seed)
    trades = []
    start_date = datetime(2024, 11, 1, tzinfo=timezone.utc)

    for i in range(n):
        instrument = random.choice(INSTRUMENTS)
        strategy   = random.choice(STRATEGIES)
        direction  = random.choice(["LONG", "SHORT"])

        base  = BASE_PRICES[instrument]
        vol   = VOLATILITY[instrument]
        entry = round(base + random.uniform(-vol, vol), 5)

        # Slight bias toward winners (60%) to simulate a real edge
        win = random.random() < 0.60
        move = random.uniform(0.3 * vol, 2.5 * vol)
        if direction == "LONG":
            exit_price = round(entry + move if win else entry - move * 0.6, 5)
        else:
            exit_price = round(entry - move if win else entry + move * 0.6, 5)

        entry_time = start_date + timedelta(
            days=random.randint(0, 180),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
        )
        duration   = timedelta(minutes=random.randint(5, 480))
        exit_time  = entry_time + duration

        lot_size = round(random.choice([0.1, 0.25, 0.5, 1.0, 2.0]), 2)

        pnl = (exit_price - entry) * lot_size if direction == "LONG" \
              else (entry - exit_price) * lot_size

        trades.append({
            "id":          i + 1,
            "instrument":  instrument,
            "direction":   direction,
            "entry_price": entry,
            "exit_price":  exit_price,
            "lot_size":    lot_size,
            "entry_time":  entry_time,
            "exit_time":   exit_time,
            "strategy":    strategy,
            "notes":       None,
            "pnl":         round(pnl, 4),
        })

    return trades
