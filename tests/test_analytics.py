"""
Test Suite
==========
Tests for Trade dataclass, analytics functions, and report generation.
Run with: pytest tests/ -v
"""

import pytest
import pandas as pd
from datetime import datetime, timezone, timedelta
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from trade_journal import Trade
from analytics import (
    build_dataframe,
    win_rate,
    profit_factor,
    expectancy,
    risk_reward_ratio,
    max_drawdown,
    sharpe_ratio,
    performance_summary,
    strategy_breakdown,
    monthly_performance,
    cumulative_pnl,
    drawdown_series,
)
from sample_data import generate_trades


# ─── Fixtures ────────────────────────────────────────────────────────────────

def make_trade_dict(
    instrument="EURUSD",
    direction="LONG",
    entry_price=1.0850,
    exit_price=1.0900,
    lot_size=1.0,
    strategy="Test_Strategy",
    offset_days=0,
    duration_min=60,
):
    base = datetime(2024, 11, 1, 10, 0, tzinfo=timezone.utc)
    entry = base + timedelta(days=offset_days)
    exit_ = entry + timedelta(minutes=duration_min)
    return {
        "id": 1,
        "instrument": instrument,
        "direction": direction,
        "entry_price": entry_price,
        "exit_price": exit_price,
        "lot_size": lot_size,
        "entry_time": entry,
        "exit_time": exit_,
        "strategy": strategy,
        "notes": None,
    }


@pytest.fixture
def single_winner():
    return build_dataframe([make_trade_dict(entry_price=1.0850, exit_price=1.0900)])


@pytest.fixture
def single_loser():
    return build_dataframe([make_trade_dict(entry_price=1.0850, exit_price=1.0800)])


@pytest.fixture
def mixed_trades():
    raw = [
        make_trade_dict(entry_price=1.0850, exit_price=1.0900, offset_days=0),   # +0.005
        make_trade_dict(entry_price=1.0900, exit_price=1.0850, offset_days=1),   # -0.005
        make_trade_dict(entry_price=1.0850, exit_price=1.0950, offset_days=2),   # +0.010
        make_trade_dict(entry_price=1.0950, exit_price=1.0900, offset_days=3),   # -0.005
        make_trade_dict(entry_price=1.0900, exit_price=1.0980, offset_days=4),   # +0.008
    ]
    return build_dataframe(raw)


@pytest.fixture
def multi_strategy():
    raw = [
        make_trade_dict(entry_price=1.08, exit_price=1.09, strategy="ICT"),
        make_trade_dict(entry_price=1.09, exit_price=1.08, strategy="ICT"),
        make_trade_dict(entry_price=1.08, exit_price=1.10, strategy="OB_Retest"),
    ]
    return build_dataframe(raw)


@pytest.fixture
def sample_df():
    return build_dataframe(generate_trades(n=50, seed=99))


# ─── Trade dataclass tests ────────────────────────────────────────────────────

class TestTrade:
    def test_long_pnl_positive_on_up_move(self):
        t = Trade(
            instrument="EURUSD", direction="LONG",
            entry_price=1.0850, exit_price=1.0900,
            lot_size=1.0,
            entry_time=datetime(2024, 1, 1, tzinfo=timezone.utc),
            exit_time=datetime(2024, 1, 1, 1, tzinfo=timezone.utc),
            strategy="Test",
        )
        assert t.pnl == pytest.approx(0.005, rel=1e-4)

    def test_short_pnl_positive_on_down_move(self):
        t = Trade(
            instrument="GBPUSD", direction="SHORT",
            entry_price=1.2700, exit_price=1.2650,
            lot_size=1.0,
            entry_time=datetime(2024, 1, 1, tzinfo=timezone.utc),
            exit_time=datetime(2024, 1, 1, 1, tzinfo=timezone.utc),
            strategy="Test",
        )
        assert t.pnl == pytest.approx(0.005, rel=1e-4)

    def test_invalid_direction_raises(self):
        with pytest.raises(ValueError, match="LONG or SHORT"):
            Trade(
                instrument="EURUSD", direction="BUY",
                entry_price=1.0850, exit_price=1.0900,
                lot_size=1.0,
                entry_time=datetime(2024, 1, 1, tzinfo=timezone.utc),
                exit_time=datetime(2024, 1, 1, 1, tzinfo=timezone.utc),
                strategy="Test",
            )

    def test_negative_lot_size_raises(self):
        with pytest.raises(ValueError, match="Lot size"):
            Trade(
                instrument="EURUSD", direction="LONG",
                entry_price=1.0850, exit_price=1.0900,
                lot_size=-1.0,
                entry_time=datetime(2024, 1, 1, tzinfo=timezone.utc),
                exit_time=datetime(2024, 1, 1, 1, tzinfo=timezone.utc),
                strategy="Test",
            )

    def test_duration_minutes(self):
        t = Trade(
            instrument="EURUSD", direction="LONG",
            entry_price=1.0850, exit_price=1.0900,
            lot_size=1.0,
            entry_time=datetime(2024, 1, 1, 9, 0, tzinfo=timezone.utc),
            exit_time=datetime(2024, 1, 1, 10, 30, tzinfo=timezone.utc),
            strategy="Test",
        )
        assert t.duration_minutes == 90.0

    def test_is_winner_true(self):
        t = Trade(
            instrument="EURUSD", direction="LONG",
            entry_price=1.0850, exit_price=1.0900,
            lot_size=1.0,
            entry_time=datetime(2024, 1, 1, tzinfo=timezone.utc),
            exit_time=datetime(2024, 1, 1, 1, tzinfo=timezone.utc),
            strategy="Test",
        )
        assert t.is_winner is True


# ─── Analytics tests ──────────────────────────────────────────────────────────

class TestWinRate:
    def test_all_winners(self, single_winner):
        assert win_rate(single_winner) == 1.0

    def test_all_losers(self, single_loser):
        assert win_rate(single_loser) == 0.0

    def test_mixed(self, mixed_trades):
        assert win_rate(mixed_trades) == pytest.approx(0.6, rel=1e-4)

    def test_empty_returns_zero(self):
        assert win_rate(pd.DataFrame()) == 0.0


class TestProfitFactor:
    def test_no_losses_returns_inf(self, single_winner):
        assert profit_factor(single_winner) == float("inf")

    def test_profitable_above_one(self, mixed_trades):
        assert profit_factor(mixed_trades) > 1.0

    def test_no_winners_returns_zero(self, single_loser):
        assert profit_factor(single_loser) == 0.0


class TestExpectancy:
    def test_positive_for_profitable_set(self, mixed_trades):
        assert expectancy(mixed_trades) > 0

    def test_negative_for_losing_set(self, single_loser):
        assert expectancy(single_loser) < 0

    def test_empty_returns_zero(self):
        assert expectancy(pd.DataFrame()) == 0.0


class TestDrawdown:
    def test_max_drawdown_non_positive(self, mixed_trades):
        assert max_drawdown(mixed_trades) <= 0

    def test_drawdown_series_length(self, mixed_trades):
        dd = drawdown_series(mixed_trades)
        assert len(dd) == len(mixed_trades)

    def test_no_drawdown_on_all_winners(self):
        raw = [
            make_trade_dict(entry_price=1.08, exit_price=1.09, offset_days=i)
            for i in range(5)
        ]
        df = build_dataframe(raw)
        assert max_drawdown(df) == 0.0


class TestSharpe:
    def test_returns_float(self, mixed_trades):
        result = sharpe_ratio(mixed_trades)
        assert isinstance(result, float)

    def test_single_trade_returns_zero(self, single_winner):
        assert sharpe_ratio(single_winner) == 0.0


class TestPerformanceSummary:
    def test_keys_present(self, mixed_trades):
        summary = performance_summary(mixed_trades)
        expected_keys = [
            "total_trades", "winners", "losers", "win_rate",
            "total_pnl", "profit_factor", "expectancy",
            "max_drawdown", "sharpe_ratio",
        ]
        for key in expected_keys:
            assert key in summary

    def test_empty_returns_error(self):
        result = performance_summary(pd.DataFrame())
        assert "error" in result


class TestStrategyBreakdown:
    def test_returns_dataframe(self, multi_strategy):
        result = strategy_breakdown(multi_strategy)
        assert isinstance(result, pd.DataFrame)

    def test_correct_strategy_count(self, multi_strategy):
        result = strategy_breakdown(multi_strategy)
        assert len(result) == 2

    def test_sorted_by_pnl_descending(self, multi_strategy):
        result = strategy_breakdown(multi_strategy)
        pnls = result["total_pnl"].tolist()
        assert pnls == sorted(pnls, reverse=True)


class TestMonthlyPerformance:
    def test_returns_dataframe(self, sample_df):
        result = monthly_performance(sample_df)
        assert isinstance(result, pd.DataFrame)

    def test_columns_present(self, sample_df):
        result = monthly_performance(sample_df)
        for col in ["month", "trades", "total_pnl", "win_rate"]:
            assert col in result.columns


# ─── Sample data tests ────────────────────────────────────────────────────────

class TestSampleData:
    def test_generates_correct_count(self):
        trades = generate_trades(n=50)
        assert len(trades) == 50

    def test_reproducible_with_seed(self):
        t1 = generate_trades(n=10, seed=1)
        t2 = generate_trades(n=10, seed=1)
        assert t1 == t2

    def test_all_required_fields_present(self):
        trades = generate_trades(n=5)
        required = ["instrument", "direction", "entry_price",
                    "exit_price", "lot_size", "entry_time", "exit_time", "strategy"]
        for trade in trades:
            for field in required:
                assert field in trade

    def test_direction_values_valid(self):
        trades = generate_trades(n=20)
        for t in trades:
            assert t["direction"] in ("LONG", "SHORT")

    def test_build_dataframe_no_errors(self):
        trades = generate_trades(n=100)
        df = build_dataframe(trades)
        assert len(df) == 100
        assert "pnl" in df.columns
        assert "is_winner" in df.columns
