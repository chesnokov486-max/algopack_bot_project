from __future__ import annotations

from datetime import datetime, timedelta


class Deduplicator:
    def __init__(self, window_minutes: int = 5) -> None:
        self.window = timedelta(minutes=window_minutes)
        self._last_sent: dict[tuple[str, str, str], datetime] = {}

    def should_send(self, signal) -> bool:
        key = (signal.market, signal.ticker, signal.signal_type)
        now = signal.event_time

        prev = self._last_sent.get(key)
        if prev is not None and now - prev < self.window:
            return False

        self._last_sent[key] = now
        return True