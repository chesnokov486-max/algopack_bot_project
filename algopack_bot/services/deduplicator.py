from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, Tuple

from algopack_bot.core.models import SignalEvent


@dataclass
class Deduplicator:
    window_minutes: int

    def __post_init__(self) -> None:
        self._seen: Dict[Tuple[str, str, str, str], datetime] = {}

    def should_send(self, signal: SignalEvent) -> bool:
        key = (
            signal.market,
            signal.ticker,
            signal.event_type,
            signal.direction or "unknown",
        )
        now = signal.event_time
        last_time = self._seen.get(key)
        if last_time and now - last_time < timedelta(minutes=self.window_minutes):
            return False
        self._seen[key] = now
        self._cleanup(now)
        return True

    def _cleanup(self, now: datetime) -> None:
        threshold = now - timedelta(minutes=self.window_minutes * 3)
        for key, dt in list(self._seen.items()):
            if dt < threshold:
                del self._seen[key]
