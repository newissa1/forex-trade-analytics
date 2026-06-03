# Forex Trade Analytics Engine

A production-grade Python analytics engine for tracking and analysing trading performance across Forex and crypto markets.

Built with object-oriented Python, PostgreSQL, and Pandas. Computes the full suite of trading performance metrics from raw trade records — win rate, drawdown, expectancy, profit factor, Sharpe ratio, and more — and outputs structured reports to the console, CSV, or JSON.

---

## Features

- **Trade Journal** — OOP-designed `Trade` dataclass and `TradeJournal` class with PostgreSQL persistence
- **Analytics Engine** — Pure function analytics layer computing all standard performance metrics
- **Strategy Breakdown** — Per-strategy performance comparison across any number of configurations
- **Monthly Performance** — Time-series breakdown of PnL, trade count, and win rate by month
- **Report Generator** — Console, CSV, and JSON output for downstream reporting or dashboards
- **Sample Data Generator** — Reproducible synthetic trade data for demo and testing without a live DB
- **Full Test Suite** — 40+ pytest unit and integration tests covering all analytics functions

---

## Metrics Computed

| Metric | Description |
|---|---|
| Win Rate | Percentage of profitable trades |
| Total PnL | Sum of all trade PnL |
| Profit Factor | Gross profit / gross loss |
| Expectancy | Average expected PnL per trade |
| Risk/Reward Ratio | Average win / average loss |
| Max Drawdown | Largest peak-to-trough equity decline |
| Max Drawdown % | Drawdown as percentage of peak equity |
| Sharpe Ratio | Annualised risk-adjusted return |
| Monthly Breakdown | PnL, trades, and win rate by month |
| Strategy Breakdown | Per-strategy comparison across all metrics |

---

## Project Structure

```
forex-trade-analytics/
├── main.py                  # Entry point and CLI
├── requirements.txt
├── src/
│   ├── trade_journal.py     # Trade dataclass + PostgreSQL journal
│   ├── analytics.py         # Performance metric calculations
│   ├── reports.py           # Console, CSV, and JSON reporting
│   └── sample_data.py       # Synthetic trade data generator
├── tests/
│   └── test_analytics.py    # pytest test suite (40+ tests)
└── docs/
    └── schema.sql           # PostgreSQL schema reference
```

---

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run with sample data (no database required)

```bash
python main.py
```

### 3. Export reports to a folder

```bash
python main.py --export reports/
```

This generates:
- `reports/trade_log.csv` — full trade log with cumulative PnL and drawdown
- `reports/summary.json` — performance summary as JSON

### 4. Run with PostgreSQL

```bash
export DB_URL=postgresql://user:password@localhost:5432/trades
python main.py --db
```

---

## Sample Output

```
============================================
  TRADE PERFORMANCE REPORT
  Generated: 2024-11-15 09:42
============================================

  OVERVIEW
  ------------------------------------------
  Total trades           100
  Winners / Losers       60 / 40
  Win rate               60.0%

  PnL
  ------------------------------------------
  Total PnL              1.2847
  Avg PnL per trade      0.0128
  Best trade             0.2500
  Worst trade           -0.1200

  RISK
  ------------------------------------------
  Max drawdown          -0.3200
  Max drawdown %        -12.4%
  Profit factor          1.84
  Expectancy             0.0128
  Risk/Reward ratio      1.23
  Sharpe ratio           2.14

  ACTIVITY
  ------------------------------------------
  Avg duration (min)     142.5
  Instruments            BTCUSD, ETHUSD, EURUSD...
  Strategies             Asian_Range_Break, FVG_Fill...

============================================

STRATEGY BREAKDOWN
 strategy  trades win_rate  total_pnl  expectancy  max_drawdown  sharpe
  FVG_Fill      28    64.3%     0.4821      0.0172       -0.1800    1.92
       ICT      25    60.0%     0.3950      0.0158       -0.2100    1.74
  OB_Retest     24    58.3%     0.2847      0.0119       -0.1500    1.61
  Asian_Range   23    56.5%     0.1229      0.0053       -0.3200    0.88
```

---

## Running Tests

```bash
pytest tests/ -v
```

```bash
pytest tests/ -v --cov=src --cov-report=term-missing
```

---

## Database Schema

```sql
CREATE TABLE trades (
    id          SERIAL PRIMARY KEY,
    instrument  VARCHAR(20)   NOT NULL,
    direction   VARCHAR(5)    NOT NULL,  -- 'LONG' or 'SHORT'
    entry_price NUMERIC(18,5) NOT NULL,
    exit_price  NUMERIC(18,5) NOT NULL,
    lot_size    NUMERIC(10,4) NOT NULL,
    entry_time  TIMESTAMPTZ   NOT NULL,
    exit_time   TIMESTAMPTZ   NOT NULL,
    strategy    VARCHAR(100)  NOT NULL,
    notes       TEXT,
    created_at  TIMESTAMPTZ   DEFAULT NOW()
);
```

---

## Tech Stack

- **Python 3.11+** — OOP architecture, dataclasses, type hints
- **Pandas / NumPy** — Analytics and data manipulation
- **PostgreSQL + psycopg2** — Trade persistence and querying
- **pytest** — Full test coverage with fixtures
- **Docker** — Ready for containerised deployment

---

## Background

This project was built to support live discretionary trading across Forex and crypto markets, replacing a manual Excel-based reporting process that took 3+ hours per session. The automated pipeline now runs in under 10 minutes, covering 300+ live trades across multiple strategy configurations.

The analytics functions are designed to be composable — each metric is a pure function that takes a DataFrame and returns a value, making them easy to test, extend, and pipe into downstream tools such as Streamlit dashboards or REST APIs.

---

## Author

**Neema William Urassa**
[linkedin.com/in/neema-urassa](https://www.linkedin.com/in/neema-urassa) | [github.com/newissa1](https://github.com/newissa1)
