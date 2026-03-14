from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from algopack_bot.core.models import SignalEvent


class SQLiteStorage:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS signals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_time TEXT NOT NULL,
                    market TEXT NOT NULL,
                    ticker TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    direction TEXT,
                    score INTEGER NOT NULL,
                    confidence TEXT NOT NULL,
                    headline TEXT NOT NULL,
                    reasons_json TEXT NOT NULL,
                    raw_json TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()

    def save_signal(self, signal: SignalEvent) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO signals (
                    event_time, market, ticker, event_type, direction, score,
                    confidence, headline, reasons_json, raw_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    signal.event_time.isoformat(),
                    signal.market,
                    signal.ticker,
                    signal.event_type,
                    signal.direction,
                    signal.score,
                    signal.confidence,
                    signal.headline,
                    json.dumps(signal.reasons, ensure_ascii=False),
                    json.dumps(signal.raw, ensure_ascii=False),
                ),
            )
            conn.commit()
