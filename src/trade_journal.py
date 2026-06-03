"""
Trade Journal
=============
Manages trade ingestion, storage, and retrieval using PostgreSQL.
Supports Forex and crypto instruments.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class Trade:
    """Represents a single trade record."""
    instrument: str
    direction: str          # 'LONG' or 'SHORT'
    entry_price: float
    exit_price: float
    lot_size: float
    entry_time: datetime
    exit_time: datetime
    strategy: str
    notes: Optional[str] = None
    id: Optional[int] = None

    def __post_init__(self):
        self.direction = self.direction.upper()
        if self.direction not in ("LONG", "SHORT"):
            raise ValueError(f"Direction must be LONG or SHORT, got: {self.direction}")
        if self.lot_size <= 0:
            raise ValueError("Lot size must be positive.")
        if self.entry_price <= 0 or self.exit_price <= 0:
            raise ValueError("Prices must be positive.")

    @property
    def pnl(self) -> float:
        """Calculate raw PnL based on direction."""
        if self.direction == "LONG":
            return (self.exit_price - self.entry_price) * self.lot_size
        return (self.entry_price - self.exit_price) * self.lot_size

    @property
    def pips(self) -> float:
        """Calculate pip movement (assumes 4 decimal place pairs)."""
        raw = self.exit_price - self.entry_price
        if self.direction == "SHORT":
            raw = -raw
        return round(raw * 10000, 1)

    @property
    def duration_minutes(self) -> float:
        """Trade duration in minutes."""
        delta = self.exit_time - self.entry_time
        return round(delta.total_seconds() / 60, 2)

    @property
    def is_winner(self) -> bool:
        return self.pnl > 0


class TradeJournal:
    """
    Manages trade records in a PostgreSQL database.
    Uses context manager for safe connection handling.
    """

    CREATE_TABLE_SQL = """
        CREATE TABLE IF NOT EXISTS trades (
            id          SERIAL PRIMARY KEY,
            instrument  VARCHAR(20)  NOT NULL,
            direction   VARCHAR(5)   NOT NULL,
            entry_price NUMERIC(18,5) NOT NULL,
            exit_price  NUMERIC(18,5) NOT NULL,
            lot_size    NUMERIC(10,4) NOT NULL,
            entry_time  TIMESTAMPTZ  NOT NULL,
            exit_time   TIMESTAMPTZ  NOT NULL,
            strategy    VARCHAR(100) NOT NULL,
            notes       TEXT,
            created_at  TIMESTAMPTZ  DEFAULT NOW()
        );
        CREATE INDEX IF NOT EXISTS idx_trades_strategy  ON trades(strategy);
        CREATE INDEX IF NOT EXISTS idx_trades_instrument ON trades(instrument);
        CREATE INDEX IF NOT EXISTS idx_trades_entry_time ON trades(entry_time);
    """

    INSERT_SQL = """
        INSERT INTO trades
            (instrument, direction, entry_price, exit_price,
             lot_size, entry_time, exit_time, strategy, notes)
        VALUES
            (%(instrument)s, %(direction)s, %(entry_price)s, %(exit_price)s,
             %(lot_size)s, %(entry_time)s, %(exit_time)s, %(strategy)s, %(notes)s)
        RETURNING id;
    """

    def __init__(self, db_url: str):
        self._db_url = db_url
        self._conn = None

    def connect(self):
        try:
            import psycopg2
            self._conn = psycopg2.connect(self._db_url)
            logger.info("Connected to database.")
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            raise

    def disconnect(self):
        if self._conn:
            self._conn.close()
            logger.info("Database connection closed.")

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()

    def initialise(self):
        """Create tables if they do not exist."""
        with self._conn.cursor() as cur:
            cur.execute(self.CREATE_TABLE_SQL)
        self._conn.commit()
        logger.info("Database initialised.")

    def insert_trade(self, trade: Trade) -> int:
        """Insert a trade and return its assigned ID."""
        with self._conn.cursor() as cur:
            cur.execute(self.INSERT_SQL, {
                "instrument":  trade.instrument,
                "direction":   trade.direction,
                "entry_price": trade.entry_price,
                "exit_price":  trade.exit_price,
                "lot_size":    trade.lot_size,
                "entry_time":  trade.entry_time,
                "exit_time":   trade.exit_time,
                "strategy":    trade.strategy,
                "notes":       trade.notes,
            })
            trade_id = cur.fetchone()[0]
        self._conn.commit()
        logger.info(f"Trade inserted with id={trade_id}.")
        return trade_id

    def fetch_all(self, strategy: Optional[str] = None) -> list[dict]:
        """Fetch all trades, optionally filtered by strategy."""
        sql = "SELECT * FROM trades"
        params = []
        if strategy:
            sql += " WHERE strategy = %s"
            params.append(strategy)
        sql += " ORDER BY entry_time ASC;"
        with self._conn.cursor() as cur:
            cur.execute(sql, params)
            cols = [desc[0] for desc in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]

    def fetch_by_instrument(self, instrument: str) -> list[dict]:
        sql = "SELECT * FROM trades WHERE instrument = %s ORDER BY entry_time ASC;"
        with self._conn.cursor() as cur:
            cur.execute(sql, (instrument,))
            cols = [desc[0] for desc in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]
