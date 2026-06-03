-- Forex Trade Analytics Engine
-- PostgreSQL Schema
-- Run this to initialise the database before using main.py --db

CREATE TABLE IF NOT EXISTS trades (
    id          SERIAL PRIMARY KEY,
    instrument  VARCHAR(20)   NOT NULL,
    direction   VARCHAR(5)    NOT NULL CHECK (direction IN ('LONG', 'SHORT')),
    entry_price NUMERIC(18,5) NOT NULL,
    exit_price  NUMERIC(18,5) NOT NULL,
    lot_size    NUMERIC(10,4) NOT NULL CHECK (lot_size > 0),
    entry_time  TIMESTAMPTZ   NOT NULL,
    exit_time   TIMESTAMPTZ   NOT NULL,
    strategy    VARCHAR(100)  NOT NULL,
    notes       TEXT,
    created_at  TIMESTAMPTZ   DEFAULT NOW()
);

-- Indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_trades_strategy   ON trades(strategy);
CREATE INDEX IF NOT EXISTS idx_trades_instrument ON trades(instrument);
CREATE INDEX IF NOT EXISTS idx_trades_entry_time ON trades(entry_time);
CREATE INDEX IF NOT EXISTS idx_trades_direction  ON trades(direction);
