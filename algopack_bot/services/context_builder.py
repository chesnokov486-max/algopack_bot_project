from __future__ import annotations

from dataclasses import dataclass


@dataclass
class MarketContext:
    market: str
    ticker: str
    imbalance_val: float | None = None
    imbalance_vol: float | None = None
    spread_bbo: float | None = None
    vol_b: float | None = None
    vol_s: float | None = None
    oi_bias: str | None = None


class ContextBuilder:
    def __init__(self) -> None:
        self._obstats_idx: dict[tuple[str, str], dict] = {}
        self._futoi_idx: dict[str, list[dict]] = {}

    def build_indexes(self, market_obstats: dict[str, list[dict]], futoi_rows: list[dict]) -> None:
        self._obstats_idx.clear()
        self._futoi_idx.clear()

        for market, rows in market_obstats.items():
            for row in rows:
                ticker = str(row.get("ticker", "")).upper().strip()
                if not ticker:
                    continue
                self._obstats_idx[(market.lower(), ticker)] = row

        for row in futoi_rows:
            ticker = str(row.get("ticker", "")).upper().strip()
            if not ticker:
                continue
            self._futoi_idx.setdefault(ticker, []).append(row)

    def get_context(self, market: str, ticker: str) -> MarketContext:
        market_key = market.lower()
        ticker_key = ticker.upper()

        obs = self._obstats_idx.get((market_key, ticker_key), {})
        oi_bias = self._build_oi_bias(ticker_key) if market_key == "fo" else None

        return MarketContext(
            market=market_key,
            ticker=ticker_key,
            imbalance_val=self._to_float(obs.get("imbalance_val")),
            imbalance_vol=self._to_float(obs.get("imbalance_vol")),
            spread_bbo=self._to_float(obs.get("spread_bbo")),
            vol_b=self._to_float(obs.get("vol_b")),
            vol_s=self._to_float(obs.get("vol_s")),
            oi_bias=oi_bias,
        )

    def _build_oi_bias(self, ticker: str) -> str | None:
        rows = self._futoi_idx.get(ticker)
        if not rows:
            return None

        fiz = next((r for r in rows if str(r.get("clgroup", "")).upper() == "FIZ"), None)
        yur = next((r for r in rows if str(r.get("clgroup", "")).upper() == "YUR"), None)

        if fiz and yur:
            fiz_pos = self._to_float(fiz.get("pos")) or 0.0
            yur_pos = self._to_float(yur.get("pos")) or 0.0

            if fiz_pos > 0 and yur_pos < 0:
                return "fiz_long_vs_yur_short"
            if fiz_pos < 0 and yur_pos > 0:
                return "fiz_short_vs_yur_long"

        return None

    def _to_float(self, value):
        try:
            if value is None or value == "":
                return None
            return float(value)
        except (TypeError, ValueError):
            return None