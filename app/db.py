"""SQLite database layer. Plain sqlite3, no ORM — fast to ship, easy to read."""
from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(os.environ.get("CLV_DB_PATH", "data/clv.db"))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    bankroll_start REAL NOT NULL DEFAULT 1000.0,
    bankroll_current REAL NOT NULL DEFAULT 1000.0,
    plan TEXT NOT NULL DEFAULT 'free',  -- 'free' | 'pro'
    plan_expires_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS bets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    sport TEXT NOT NULL,
    league TEXT NOT NULL,
    book TEXT NOT NULL,
    bet_type TEXT NOT NULL,            -- 'spread' | 'total' | 'moneyline' | 'prop'
    selection TEXT NOT NULL,           -- e.g. 'Lakers -3' or 'Over 47.5'
    line_received TEXT,                -- e.g. '-110' (American) or '47.5' (points)
    decimal_received REAL NOT NULL,    -- always stored as decimal
    closing_line TEXT,                 -- American or points, raw input
    decimal_closing REAL,
    clv_pct REAL,
    stake REAL NOT NULL,
    result TEXT,                       -- 'win' | 'loss' | 'push' | NULL=pending
    pnl REAL,
    notes TEXT,
    game_date TEXT NOT NULL,
    settled_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_bets_user ON bets(user_id);
CREATE INDEX IF NOT EXISTS idx_bets_user_date ON bets(user_id, game_date);
CREATE INDEX IF NOT EXISTS idx_bets_settled ON bets(user_id, result);
"""


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db():
    conn = get_conn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with db() as conn:
        conn.executescript(SCHEMA)
