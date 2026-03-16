from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import List


@dataclass
class AlertEvent:
    market: str
    ticker: str
    event_type: str
    event_time: datetime
    direction: str
    threshold: float | None
    value: float | None
    raw_payload: dict


class AlertNormalizer:
    def normalize(
        self,
        market: str,
        rows: list[dict],
        watchlist: list[str],
    ) -> List[AlertEvent]:
        watch = {x.upper() for x in watchlist}
        result: List[AlertEvent] = []

        for row in rows:
            ticker = str(row.get("ticker", "")).upper().strip()
            if not ticker:
                continue
            if ticker not in watch:
                continue

            alert_type = str(row.get("alert_type", "")).strip()
            if not alert_type:
                continue

            systime = row.get("systime")
            tradedate = row.get("tradedate")
            tradetime = row.get("tradetime")

            event_time = self._parse_dt(systime, tradedate, tradetime)
            direction = self._infer_direction(alert_type, row)

            result.append(
                AlertEvent(
                    market=market,
                    ticker=ticker,
                    event_type=alert_type,
                    event_time=event_time,
                    direction=direction,
                    threshold=self._to_float(row.get("threshold")),
                    value=self._to_float(row.get("value")),
                    raw_payload=row,
                )
            )

        return result

    def _infer_direction(self, alert_type: str, row: dict) -> str:
        t = alert_type.lower()

        if t.endswith("-") or "short" in t or "ask" in t or "vol_s" in t:
            return "down"
        if t.endswith("+") or "high" in t or "bid" in t or "vol_b" in t:
            return "up"

        value = self._to_float(row.get("value"))
        threshold = self._to_float(row.get("threshold"))

        if value is not None and threshold is not None:
            if value > threshold:
                return "up"
            if value < threshold:
                return "down"

        return "neutral"

    def _parse_dt(self, systime, tradedate, tradetime) -> datetime:
        if systime:
            try:
                return datetime.strptime(str(systime), "%Y-%m-%d %H:%M:%S")
            except ValueError:
                pass

        if tradedate and tradetime:
            try:
                return datetime.strptime(
                    f"{tradedate} {tradetime}",
                    "%Y-%m-%d %H:%M:%S"
                )
            except ValueError:
                pass

        return datetime.now()

    def _to_float(self, value):
        try:
            if value is None or value == "":
                return None
            return float(value)
        except (TypeError, ValueError):
            return None