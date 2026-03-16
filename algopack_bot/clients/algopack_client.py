from __future__ import annotations

import logging
from datetime import datetime
from typing import Dict, List, Tuple

from moexalgo import Market, session

logger = logging.getLogger(__name__)


class AlgoPackClient:
    """
    Клиент Algopack через официальную библиотеку moexalgo.

    В .env можно хранить:
        ALGOPACK_API_KEY=Bearer xxxxx

    Для moexalgo префикс Bearer нужно убрать,
    поэтому делаем это автоматически внутри клиента.
    """

    def __init__(self, http=None) -> None:
        self.http = http
        self._cache: Dict[Tuple[str, str, str], List[dict]] = {}

        token = getattr(http, "api_key", "") if http is not None else ""
        token = (token or "").strip()
        if token.startswith("Bearer "):
            token = token[len("Bearer "):].strip()

        if not token:
            raise ValueError(
                "Пустой API token. Проверь ALGOPACK_API_KEY в .env"
            )

        session.TOKEN = token

        self._markets = {
            "eq": Market("EQ"),
            "fo": Market("FO"),
            "fx": Market("FX"),
        }

    def get_megaalerts(self, market: str, date_str: str) -> List[dict]:
        return self._fetch_market_dataset(
            market=market,
            dataset="alerts",
            date_str=date_str,
        )

    def get_obstats(self, market: str, date_str: str) -> List[dict]:
        return self._fetch_market_dataset(
            market=market,
            dataset="obstats",
            date_str=date_str,
        )

    def get_trade_stats(self, market: str, date_str: str) -> List[dict]:
        return self._fetch_market_dataset(
            market=market,
            dataset="tradestats",
            date_str=date_str,
        )

    def get_futoi(self, date_str: str) -> List[dict]:
        return self._fetch_market_dataset(
            market="fo",
            dataset="futoi",
            date_str=date_str,
        )

    def _fetch_market_dataset(
        self,
        market: str,
        dataset: str,
        date_str: str,
    ) -> List[dict]:
        market_key = market.lower()
        cache_key = (market_key, dataset, date_str)

        if cache_key in self._cache:
            return self._cache[cache_key]

        if market_key not in self._markets:
            raise ValueError(f"Unsupported market: {market}")

        m = self._markets[market_key]

        if dataset == "alerts":
            rows = list(m.alerts(date=date_str, latest=True, native=True))
        elif dataset == "obstats":
            rows = list(m.obstats(date=date_str, latest=True, native=True))
        elif dataset == "tradestats":
            rows = list(m.tradestats(date=date_str, latest=True, native=True))
        elif dataset == "futoi":
            rows = list(m.futoi(date=date_str, native=True))
        else:
            raise ValueError(f"Unsupported dataset: {dataset}")

        logger.info(
            "Fetched %s/%s (%s rows)",
            market_key,
            dataset,
            len(rows),
        )

        self._cache[cache_key] = rows
        return rows

    def clear_cache(self) -> None:
        self._cache.clear()

    @staticmethod
    def today_moscow_str() -> str:
        return datetime.now().strftime("%Y-%m-%d")