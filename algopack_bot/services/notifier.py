from __future__ import annotations

import logging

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

    def notify_signal(self, signal) -> None:
        if self.print_to_console:
            print("\n" + "=" * 80)
            print(signal.message)
            print("=" * 80)

        if self.bot_token and self.chat_id:
            self._send_telegram(signal.message)

    def _send_telegram(self, text: str) -> None:
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": text,
        }

        try:
            response = requests.post(url, json=payload, timeout=15)
            response.raise_for_status()
            # print("Telegram sent:", response.text)
            print("Telegram sent:")
        except Exception as exc:
            print("Telegram send failed:", exc)
            raise