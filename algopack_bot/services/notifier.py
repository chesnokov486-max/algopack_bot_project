from __future__ import annotations

import logging
import time

import requests

logger = logging.getLogger(__name__)


class Notifier:
    def __init__(
        self,
        bot_token: str = "",
        chat_id: str = "",
        print_to_console: bool = True,
    ) -> None:
        self.bot_token = (bot_token or "").strip()
        self.chat_id = (chat_id or "").strip()
        self.print_to_console = print_to_console

    def notify_signal(self, signal) -> bool:
        return self.notify_text(signal.message)

    def notify_text(self, text: str) -> bool:
        if self.print_to_console:
            print("\n" + "=" * 80)
            print(text)
            print("=" * 80)

        if self.bot_token and self.chat_id:
            return self._send_telegram(text)

        return self.print_to_console

    def _send_telegram(self, text: str) -> bool:
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": text,
        }
        try:
            response = requests.post(url, json=payload, timeout=15)
            if response.status_code == 429:
                retry_after = self._extract_retry_after(response)
                logger.warning(
                    "Telegram rate limit hit, retry_after=%s sec, response=%s",
                    retry_after,
                    response.text,
                )
                time.sleep(retry_after)
                response = requests.post(url, json=payload, timeout=15)

            response.raise_for_status()
            return True
        except Exception as exc:
            logger.warning("Telegram send failed: %s", exc)
            return False

    def _extract_retry_after(self, response) -> int:
        try:
            payload = response.json()
        except ValueError:
            return 3

        retry_after = payload.get("parameters", {}).get("retry_after", 3)
        try:
            return max(int(retry_after), 1)
        except (TypeError, ValueError):
            return 3
