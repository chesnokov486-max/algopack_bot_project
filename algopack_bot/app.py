from __future__ import annotations

import logging
import time
from collections import defaultdict
from datetime import datetime

from algopack_bot.clients.algopack_client import AlgoPackClient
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
        raise SystemExit("Нужно заполнить ALGOPACK_API_KEY в .env в формате: Bearer ваш_токен")

    client = AlgoPackClient(settings.api_key)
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
                logger.info("Fetching %s alerts...", market)
                market_alerts[market] = client.get_megaalerts(market, date_str)
                logger.info("Fetched %s alerts: %s rows", market, len(market_alerts[market]))

                logger.info("Fetching %s obstats...", market)
                market_obstats[market] = client.get_obstats(market, date_str)
                logger.info("Fetched %s obstats: %s rows", market, len(market_obstats[market]))

            if "fo" in settings.markets:
                logger.info("Fetching fo futoi...")
                futoi_rows = client.get_futoi(date_str)
                logger.info("Fetched fo futoi: %s rows", len(futoi_rows))
            else:
                futoi_rows = []

            logger.info("Building context indexes...")
            context_builder.build_indexes(market_obstats, futoi_rows)
            logger.info("Context indexes built")

            total_normalized = 0
            total_sent = 0
            pending_notifications: dict[tuple[str, str], list] = defaultdict(list)

            for market, rows in market_alerts.items():
                logger.info("Normalizing %s alerts...", market)
                alerts = normalizer.normalize(market, rows, settings.watchlist)
                logger.info("Normalized %s alerts: %s", market, len(alerts))
                total_normalized += len(alerts)

                for alert in alerts:
                    context = context_builder.get_context(alert.market, alert.ticker)
                    signal = engine.build_signal(alert, context)
                    storage.save_signal(signal)

                    if signal.score < settings.min_score_to_notify:
                        continue
                    if storage.was_notification_sent(signal.fingerprint):
                        logger.info(
                            "Skip signal already sent to Telegram earlier: market=%s ticker=%s type=%s event_time=%s fingerprint=%s",
                            signal.market,
                            signal.ticker,
                            signal.signal_type,
                            signal.event_time.strftime("%Y-%m-%d %H:%M:%S"),
                            signal.fingerprint[:12],
                        )
                        continue
                    if not deduplicator.should_send(signal):
                        continue

                    pending_notifications[(signal.market, signal.ticker)].append(signal)

            for (market, ticker), signals in pending_notifications.items():
                message = engine.build_batch_message(market, ticker, signals)
                if notifier.notify_text(message):
                    storage.mark_notifications_sent(signals)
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
