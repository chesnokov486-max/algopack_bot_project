from __future__ import annotations

import json
import sqlite3
from pathlib import Path


class SQLiteStorage:
    def __init__(self, db_path: str) -> None:
        self.db_path = Path(db_path)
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
                    signal_type TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    score REAL NOT NULL,
                    confidence TEXT NOT NULL,
                    message TEXT NOT NULL,
                    reasons TEXT,
                    raw_payload TEXT
                )
                """
            )
            conn.commit()

    def save_signal(self, signal) -> None:
        reasons_json = json.dumps(signal.reasons, ensure_ascii=False)
        raw_payload_json = json.dumps(signal.raw_payload, ensure_ascii=False)

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO signals (
                    event_time,
                    market,
                    ticker,
                    signal_type,
                    direction,
                    score,
                    confidence,
                    message,
                    reasons,
                    raw_payload
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    signal.event_time.strftime("%Y-%m-%d %H:%M:%S"),
                    signal.market,
                    signal.ticker,
                    signal.signal_type,
                    signal.direction,
                    signal.score,
                    signal.confidence,
                    signal.message,
                    reasons_json,
                    raw_payload_json,
                ),
            )
            conn.commit()