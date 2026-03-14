from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional

from algopack_bot.core.iss import first_present
from algopack_bot.core.models import ContextSnapshot


class ContextBuilder:
    def __init__(self) -> None:
        self._obstats_index: Dict[tuple[str, str], list[dict]] = {}
        self._futoi_index: Dict[str, list[dict]] = {}

    def build_indexes(self, market_to_obstats: Dict[str, List[dict]], futoi_rows: List[dict]) -> None:
        self._obstats_index.clear()
        self._futoi_index.clear()

        for market, rows in market_to_obstats.items():
            grouped: Dict[str, list[dict]] = {}
            for row in rows:
                ticker = str(first_present(row, ["secid", "ticker", "symbol", "code"], "")).upper()
                if ticker:
                    grouped.setdefault(ticker, []).append(row)
            for ticker, ticker_rows in grouped.items():
                self._obstats_index[(market, ticker)] = sorted(ticker_rows, key=self._row_time_or_min, reverse=True)

        grouped_futoi: Dict[str, list[dict]] = {}
        for row in futoi_rows:
            ticker = str(first_present(row, ["secid", "ticker", "symbol", "code", "series"], "")).upper()
            if ticker:
                grouped_futoi.setdefault(ticker, []).append(row)
        for ticker, ticker_rows in grouped_futoi.items():
            self._futoi_index[ticker] = sorted(ticker_rows, key=self._row_time_or_min, reverse=True)

    def get_context(self, market: str, ticker: str) -> ContextSnapshot:
        ctx = ContextSnapshot(market=market, ticker=ticker)

        ob_row = self._latest((market, ticker), self._obstats_index)
        if ob_row:
            ctx.orderbook_bias, ctx.orderbook_details = self._parse_obstats(ob_row)

        if market == "fo":
            futoi_row = self._latest(ticker, self._futoi_index)
            if futoi_row:
                ctx.oi_change_hint, ctx.oi_details = self._parse_futoi(futoi_row)

        return ctx

    @staticmethod
    def _latest(key, mapping):
        rows = mapping.get(key, [])
        return rows[0] if rows else None

    @staticmethod
    def _parse_obstats(row: dict) -> tuple[Optional[str], Optional[str]]:
        bid = ContextBuilder._to_float(first_present(row, ["bid_ask_imbalance", "bidaskimbalance", "imbalance", "imb"], None))
        ask_vol = ContextBuilder._to_float(first_present(row, ["ask_vol", "askvolume", "ask_size", "askqty"], None))
        bid_vol = ContextBuilder._to_float(first_present(row, ["bid_vol", "bidvolume", "bid_size", "bidqty"], None))

        if bid is not None:
            if bid > 0:
                return "up", f"OB imbalance > 0 ({bid})"
            if bid < 0:
                return "down", f"OB imbalance < 0 ({bid})"
        if bid_vol is not None and ask_vol is not None:
            if bid_vol > ask_vol:
                return "up", f"Bid volume {bid_vol} > ask volume {ask_vol}"
            if ask_vol > bid_vol:
                return "down", f"Ask volume {ask_vol} > bid volume {bid_vol}"
        return None, None

    @staticmethod
    def _parse_futoi(row: dict) -> tuple[Optional[str], Optional[str]]:
        candidates = [
            "oi_delta",
            "delta_oi",
            "deltaoi",
            "changeoi",
            "oi_change",
            "change",
        ]
        delta = ContextBuilder._to_float(first_present(row, candidates, None))
        if delta is None:
            longs = ContextBuilder._to_float(first_present(row, ["longs", "long", "long_pos", "long_position"], None))
            shorts = ContextBuilder._to_float(first_present(row, ["shorts", "short", "short_pos", "short_position"], None))
            if longs is not None and shorts is not None:
                delta = longs - shorts
        if delta is None:
            return None, None
        if delta > 0:
            return "up", f"OI change positive ({delta})"
        if delta < 0:
            return "down", f"OI change negative ({delta})"
        return None, f"OI flat ({delta})"

    @staticmethod
    def _to_float(value) -> Optional[float]:
        if value is None or value == "":
            return None
        try:
            return float(value)
        except Exception:
            return None

    @staticmethod
    def _row_time_or_min(row: dict) -> datetime:
        for key in ["tradedate", "time", "systime", "moment", "datetime", "begin", "updated_at"]:
            val = first_present(row, [key], None)
            if val:
                text = str(val).replace("Z", "+00:00")
                try:
                    return datetime.fromisoformat(text)
                except Exception:
                    pass
        return datetime.min
