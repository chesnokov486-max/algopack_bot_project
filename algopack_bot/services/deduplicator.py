from __future__ import annotations

import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class Deduplicator:
    def __init__(self, window_minutes: int = 5) -> None:
        self.window = timedelta(minutes=window_minutes)
        self._last_sent: dict[tuple[str, str, str], datetime] = {}

    def should_send(self, signal) -> bool:
        key = (signal.market, signal.ticker, signal.signal_type)
        now = signal.event_time

        prev = self._last_sent.get(key)
        if prev is not None and now - prev < self.window:
            logger.info(
                "Skip signal by in-memory dedup: market=%s ticker=%s type=%s event_time=%s prev_sent=%s window_min=%s",
                signal.market,
                signal.ticker,
                signal.signal_type,
                now.strftime("%Y-%m-%d %H:%M:%S"),
                prev.strftime("%Y-%m-%d %H:%M:%S"),
                int(self.window.total_seconds() // 60),
            )
            return False

        self._last_sent[key] = now
        return True
