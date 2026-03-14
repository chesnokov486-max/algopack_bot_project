from __future__ import annotations

import logging
import time
from datetime import datetime

from algopack_bot.clients.algopack_client import AlgoPackClient
from algopack_bot.clients.http_client import HTTPClient
from algopack_bot.config import load_settings
from algopack_bot.logging_setup import configure_logging
from algopack_bot.services.context_builder import ContextBuilder
from algopack_bot.services.deduplicator import Deduplicator
from algopack_bot.services.normalizer import AlertNormalizer
from algopack_bot.services.notifier import Notifier
from algopack_bot.services.signal_engine import SignalEngine
from algopack_bot.services.storage import SQLiteStorage

logger = logging.getLogger(__name__)


def main() -> None:
    settings = load_settings()
    configure_logging(settings.log_level)

    if not settings.api_key or not settings.api_key.startswith("Bearer "):
        raise SystemExit(
            "Нужно заполнить ALGOPACK_API_KEY в .env в формате: Bearer ваш_токен"
        )

    http = HTTPClient(api_key=settings.api_key)
    client = AlgoPackClient(http)
    normalizer = AlertNormalizer()
    context_builder = ContextBuilder()
    engine = SignalEngine()
    deduplicator = Deduplicator(window_minutes=settings.dedup_window_min)
    notifier = Notifier(
        bot_token=settings.telegram_bot_token,
        chat_id=settings.telegram_chat_id,
        print_to_console=settings.print_to_console,
    )
    storage = SQLiteStorage(settings.sqlite_path)

    logger.info("Bot started. Watchlist: %s", settings.watchlist)

    while True:
        try:
            date_str = datetime.now().strftime("%Y-%m-%d")
            client.clear_cache()

            market_alerts: dict[str, list[dict]] = {}
            market_obstats: dict[str, list[dict]] = {}

            for market in settings.markets:
                try:
                    market_alerts[market] = client.get_megaalerts(market, date_str)
                except Exception as exc:
                    logger.exception("Failed to get megaalerts for %s: %s", market, exc)
                    market_alerts[market] = []
                try:
                    market_obstats[market] = client.get_obstats(market, date_str)
                except Exception as exc:
                    logger.warning("OBStats unavailable for %s: %s", market, exc)
                    market_obstats[market] = []

            try:
                futoi_rows = client.get_futoi(date_str) if "fo" in settings.markets else []
            except Exception as exc:
                logger.warning("FUTOI unavailable: %s", exc)
                futoi_rows = []

            context_builder.build_indexes(market_obstats, futoi_rows)

            total_normalized = 0
            total_sent = 0
            for market, rows in market_alerts.items():
                alerts = normalizer.normalize(market, rows, settings.watchlist)
                total_normalized += len(alerts)
                for alert in alerts:
                    context = context_builder.get_context(alert.market, alert.ticker)
                    signal = engine.build_signal(alert, context)
                    storage.save_signal(signal)
                    if signal.score < settings.min_score_to_notify:
                        continue
                    if not deduplicator.should_send(signal):
                        continue
                    notifier.notify_signal(signal)
                    total_sent += 1

            logger.info(
                "Cycle finished: normalized=%s, sent=%s, date=%s",
                total_normalized,
                total_sent,
                date_str,
            )
        except KeyboardInterrupt:
            logger.info("Bot stopped by user")
            return
        except Exception as exc:
            logger.exception("Main loop error: %s", exc)

        time.sleep(settings.poll_interval_sec)
