from __future__ import annotations

import logging
from datetime import datetime
from typing import Dict, List, Tuple

from algopack_bot.clients.http_client import HTTPClient
from algopack_bot.core.iss import extract_table

logger = logging.getLogger(__name__)


class AlgoPackClient:
    BASE = "https://apim.moex.com/iss/datashop/algopack"

    def __init__(self, http: HTTPClient) -> None:
        self.http = http
        self._cache: Dict[Tuple[str, str, str], List[dict]] = {}

    def get_megaalerts(self, market: str, date_str: str) -> List[dict]:
        return self._fetch_table(market, "megaalerts", date_str)

    def get_obstats(self, market: str, date_str: str) -> List[dict]:
        return self._fetch_table(market, "obstats", date_str)

    def get_trade_stats(self, market: str, date_str: str) -> List[dict]:
        return self._fetch_table(market, "tradestats", date_str)

    def get_futoi(self, date_str: str) -> List[dict]:
        return self._fetch_table("fo", "futoi", date_str)

    def _fetch_table(self, market: str, dataset: str, date_str: str) -> List[dict]:
        key = (market, dataset, date_str)
        if key in self._cache:
            return self._cache[key]

        url = f"{self.BASE}/{market}/{dataset}.json"
        payload = self.http.get_json(url, params={"date": date_str})
        table_name, rows = extract_table(payload)
        logger.info("Fetched %s/%s (%s rows, table=%s)", market, dataset, len(rows), table_name)
        self._cache[key] = rows
        return rows

    def clear_cache(self) -> None:
        self._cache.clear()

    @staticmethod
    def today_moscow_str() -> str:
        return datetime.now().strftime("%Y-%m-%d")
