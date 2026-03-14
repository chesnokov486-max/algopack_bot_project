from __future__ import annotations

import re
from datetime import datetime
from typing import Iterable, List, Optional

from algopack_bot.core.iss import first_present
from algopack_bot.core.models import AlertEvent


UP_WORDS = ["up", "buy", "bid", "рост", "покуп", "лонг", "long", "bull"]
DOWN_WORDS = ["down", "sell", "ask", "пад", "прода", "шорт", "short", "bear"]
VOLUME_WORDS = ["volume", "объем", "объём", "vol"]
PRICE_WORDS = ["price", "цена", "move", "jump", "impulse", "рывок"]
IMBALANCE_WORDS = ["imbalance", "дисбаланс", "bid", "ask", "стакан"]


class AlertNormalizer:
    def normalize(self, market: str, rows: Iterable[dict], watchlist: list[str]) -> List[AlertEvent]:
        out: List[AlertEvent] = []
        watch = set(watchlist)
        for row in rows:
            ticker = str(first_present(row, ["secid", "ticker", "symbol", "code", "series"], "")).upper()
            if not ticker or (watch and ticker not in watch):
                continue

            event_time = self._parse_time(row)
            event_text = " | ".join(
                str(v) for v in [
                    first_present(row, ["alert", "signal", "type", "name", "kind"], ""),
                    first_present(row, ["title", "message", "description", "note"], ""),
                ] if v
            )
            if not event_text:
                event_text = self._row_fingerprint(row)

            direction = self._infer_direction(row, event_text)
            event_type = self._infer_event_type(row, event_text)
            headline = self._build_headline(ticker, event_type, direction, event_text)
            score_hint = self._score_hint(event_type, direction, event_text)

            out.append(
                AlertEvent(
                    market=market,
                    ticker=ticker,
                    event_type=event_type,
                    event_time=event_time,
                    direction=direction,
                    headline=headline,
                    score_hint=score_hint,
                    raw=row,
                )
            )
        return out

    @staticmethod
    def _parse_time(row: dict) -> datetime:
        for key in ["systime", "tradedate", "time", "moment", "datetime", "updated_at", "begin"]:
            value = first_present(row, [key], None)
            if not value:
                continue
            text = str(value).replace("Z", "+00:00")
            try:
                return datetime.fromisoformat(text)
            except Exception:
                continue
        return datetime.now()

    @staticmethod
    def _infer_direction(row: dict, text: str) -> Optional[str]:
        side = str(first_present(row, ["direction", "side"], "")).lower()
        if side in {"up", "buy", "bid", "long", "bull"}:
            return "up"
        if side in {"down", "sell", "ask", "short", "bear"}:
            return "down"

        low = text.lower()
        if any(word in low for word in UP_WORDS):
            return "up"
        if any(word in low for word in DOWN_WORDS):
            return "down"

        numeric = first_present(row, ["value", "delta", "change", "pct", "ret"], None)
        try:
            num = float(numeric)
            if num > 0:
                return "up"
            if num < 0:
                return "down"
        except Exception:
            pass
        return None

    @staticmethod
    def _infer_event_type(row: dict, text: str) -> str:
        low = text.lower()
        code = str(first_present(row, ["alert", "signal", "type", "name", "kind"], "")).lower()
        combo = f"{code} {low}"
        if any(word in combo for word in VOLUME_WORDS):
            return "volume_spike"
        if any(word in combo for word in IMBALANCE_WORDS):
            return "orderbook_imbalance"
        if any(word in combo for word in PRICE_WORDS):
            return "price_impulse"
        return re.sub(r"\s+", "_", code.strip()) or "megaalert"

    @staticmethod
    def _build_headline(ticker: str, event_type: str, direction: Optional[str], raw_text: str) -> str:
        direction_ru = {"up": "вверх", "down": "вниз", None: "без направления"}[direction]
        label = {
            "volume_spike": "аномальный объём",
            "orderbook_imbalance": "дисбаланс стакана",
            "price_impulse": "ценовой импульс",
            "megaalert": "сигнал MegaAlert",
        }.get(event_type, event_type)
        return f"{ticker}: {label}, направление {direction_ru}. Источник: {raw_text[:180]}"

    @staticmethod
    def _score_hint(event_type: str, direction: Optional[str], text: str) -> int:
        score = 30
        if event_type == "volume_spike":
            score += 15
        if event_type == "orderbook_imbalance":
            score += 10
        if event_type == "price_impulse":
            score += 12
        if direction is not None:
            score += 8
        if "strong" in text.lower() or "силь" in text.lower():
            score += 5
        return score

    @staticmethod
    def _row_fingerprint(row: dict) -> str:
        return " | ".join(f"{k}={v}" for k, v in list(row.items())[:8])
