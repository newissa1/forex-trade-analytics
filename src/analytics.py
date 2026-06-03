"""
Analytics Engine
================
Computes trading performance metrics from a list of trade records.
All calculations are pure functions operating on Pandas DataFrames.
"""

import pandas as pd
import numpy as np
from typing import Optional


def build_dataframe(trades: list[dict]) -> pd.DataFrame:
    """Convert raw trade dicts (from DB) into a typed DataFrame."""
    df = pd.DataFrame(trades)
    if df.empty:
        return df
    df["entry_time"] = pd.to_datetime(df["entry_time"], utc=True)
    df["exit_time"]  = pd.to_datetime(df["exit_time"],  utc=True)
    df["entry_price"] = df["entry_price"].astype(float)
    df["exit_price"]  = df["exit_price"].astype(float)
    df["lot_size"]    = df["lot_size"].astype(float)
    df["pnl"] = df.apply(_calc_pnl, axis=1)
    df["is_winner"] = df["pnl"] > 0
    df["duration_min"] = (
        (df["exit_time"] - df["entry_time"]).dt.total_seconds() / 60
    ).round(2)
    return df.sort_values("entry_time").reset_index(drop=True)


def _calc_pnl(row) -> float:
    if row["direction"] == "LONG":
        return (row["exit_price"] - row["entry_price"]) * row["lot_size"]
    return (row["entry_price"] - row["exit_price"]) * row["lot_size"]


def win_rate(df: pd.DataFrame) -> float:
    """Win rate as a decimal (0.0 to 1.0)."""
    if df.empty:
        return 0.0
    return round(df["is_winner"].sum() / len(df), 4)


def profit_factor(df: pd.DataFrame) -> float:
    """Ratio of gross profit to gross loss. > 1.0 is profitable."""
    gross_profit = df.loc[df["pnl"] > 0, "pnl"].sum()
    gross_loss   = abs(df.loc[df["pnl"] < 0, "pnl"].sum())
    if gross_loss == 0:
        return float("inf")
    return round(gross_profit / gross_loss, 4)


def expectancy(df: pd.DataFrame) -> float:
    """
    Average expected PnL per trade.
    Expectancy = (Win Rate * Avg Win) - (Loss Rate * Avg Loss)
    """
    if df.empty:
        return 0.0
    wr = win_rate(df)
    lr = 1 - wr
    avg_win  = df.loc[df["pnl"] > 0, "pnl"].mean() if wr > 0 else 0.0
    avg_loss = abs(df.loc[df["pnl"] < 0, "pnl"].mean()) if lr > 0 else 0.0
    return round((wr * avg_win) - (lr * avg_loss), 4)


def risk_reward_ratio(df: pd.DataFrame) -> float:
    """Average win / average loss magnitude."""
    avg_win  = df.loc[df["pnl"] > 0, "pnl"].mean()
    avg_loss = abs(df.loc[df["pnl"] < 0, "pnl"].mean())
    if avg_loss == 0:
        return float("inf")
    return round(avg_win / avg_loss, 4)


def cumulative_pnl(df: pd.DataFrame) -> pd.Series:
    """Running cumulative PnL over time."""
    return df["pnl"].cumsum().rename("cumulative_pnl")


def drawdown_series(df: pd.DataFrame) -> pd.Series:
    """
    Per-trade drawdown from peak equity.
    Returns a Series of drawdown values (always <= 0).
    """
    cum = cumulative_pnl(df)
    peak = cum.cummax()
    return (cum - peak).rename("drawdown")


def max_drawdown(df: pd.DataFrame) -> float:
    """Maximum drawdown value (most negative point from peak)."""
    dd = drawdown_series(df)
    return round(dd.min(), 4)


def max_drawdown_pct(df: pd.DataFrame) -> Optional[float]:
    """Max drawdown as a percentage of peak equity."""
    cum = cumulative_pnl(df)
    peak = cum.cummax()
    dd_pct = (cum - peak) / peak.replace(0, np.nan)
    result = dd_pct.min()
    return round(result * 100, 2) if not np.isnan(result) else None


def sharpe_ratio(df: pd.DataFrame, risk_free_rate: float = 0.0) -> float:
    """
    Annualised Sharpe Ratio based on per-trade PnL.
    Assumes ~252 trading days per year.
    """
    if len(df) < 2:
        return 0.0
    excess = df["pnl"] - risk_free_rate
    if excess.std() == 0:
        return 0.0
    return round((excess.mean() / excess.std()) * np.sqrt(252), 4)


def performance_summary(df: pd.DataFrame) -> dict:
    """
    Full performance report as a dictionary.
    Suitable for printing, logging, or JSON serialisation.
    """
    if df.empty:
        return {"error": "No trades to analyse."}

    total_trades = len(df)
    winners = int(df["is_winner"].sum())
    losers  = total_trades - winners

    return {
        "total_trades":       total_trades,
        "winners":            winners,
        "losers":             losers,
        "win_rate":           f"{win_rate(df) * 100:.1f}%",
        "total_pnl":          round(df["pnl"].sum(), 4),
        "avg_pnl_per_trade":  round(df["pnl"].mean(), 4),
        "profit_factor":      profit_factor(df),
        "expectancy":         expectancy(df),
        "risk_reward_ratio":  risk_reward_ratio(df),
        "max_drawdown":       max_drawdown(df),
        "max_drawdown_pct":   max_drawdown_pct(df),
        "sharpe_ratio":       sharpe_ratio(df),
        "avg_duration_min":   round(df["duration_min"].mean(), 1),
        "best_trade":         round(df["pnl"].max(), 4),
        "worst_trade":        round(df["pnl"].min(), 4),
        "instruments_traded": sorted(df["instrument"].unique().tolist()),
        "strategies_used":    sorted(df["strategy"].unique().tolist()),
    }


def strategy_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Per-strategy performance summary as a DataFrame."""
    rows = []
    for strat, group in df.groupby("strategy"):
        rows.append({
            "strategy":     strat,
            "trades":       len(group),
            "win_rate":     f"{win_rate(group) * 100:.1f}%",
            "total_pnl":    round(group["pnl"].sum(), 4),
            "expectancy":   expectancy(group),
            "max_drawdown": max_drawdown(group),
            "sharpe":       sharpe_ratio(group),
        })
    return pd.DataFrame(rows).sort_values("total_pnl", ascending=False)


def monthly_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly PnL, trade count, and win rate breakdown."""
    df = df.copy()
    df["month"] = df["entry_time"].dt.to_period("M")
    return (
        df.groupby("month")
        .agg(
            trades=("pnl", "count"),
            total_pnl=("pnl", "sum"),
            avg_pnl=("pnl", "mean"),
            win_rate=("is_winner", "mean"),
        )
        .round(4)
        .reset_index()
    )
