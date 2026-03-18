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
    event_time_label: str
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
            event_time_label = self._build_time_label(systime, tradedate, tradetime, event_time)
            direction = self._infer_direction(alert_type, row)

            result.append(
                AlertEvent(
                    market=market,
                    ticker=ticker,
                    event_type=alert_type,
                    event_time=event_time,
                    event_time_label=event_time_label,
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
            parsed = self._try_parse_datetime(str(systime))
            if parsed is not None:
                return parsed

        if tradedate and tradetime:
            parsed = self._try_parse_datetime(f"{tradedate} {tradetime}")
            if parsed is not None:
                return parsed

        return datetime.now()

    def _build_time_label(self, systime, tradedate, tradetime, event_time: datetime) -> str:
        if systime:
            return str(systime).strip()
        if tradedate and tradetime:
            return f"{tradedate} {tradetime}".strip()
        return event_time.strftime("%Y-%m-%d %H:%M:%S")

    def _try_parse_datetime(self, value: str) -> datetime | None:
        candidate = value.strip()
        if not candidate:
            return None

        for fmt in (
            "%Y-%m-%d %H:%M:%S.%f",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%dT%H:%M:%S.%f",
            "%Y-%m-%dT%H:%M:%S",
        ):
            try:
                return datetime.strptime(candidate, fmt)
            except ValueError:
                continue

        return None

    def _to_float(self, value):
        try:
            if value is None or value == "":
                return None
            return float(value)
        except (TypeError, ValueError):
            return None
