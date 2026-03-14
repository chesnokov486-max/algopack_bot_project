from __future__ import annotations

import logging
from typing import Optional

import requests

from algopack_bot.core.models import SignalEvent

logger = logging.getLogger(__name__)


class Notifier:
    def __init__(self, bot_token: str, chat_id: str, print_to_console: bool = True) -> None:
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.print_to_console = print_to_console

    def notify(self, text: str) -> None:
        if self.print_to_console:
            print(text)
        if not (self.bot_token and self.chat_id):
            return
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        response = requests.post(url, json={"chat_id": self.chat_id, "text": text}, timeout=20)
        response.raise_for_status()

    def notify_signal(self, signal: SignalEvent) -> None:
        self.notify(format_signal(signal))


def format_signal(signal: SignalEvent) -> str:
    direction = signal.direction or "?"
    reasons = "\n".join(f"- {reason}" for reason in signal.reasons)
    return (
        f"[{signal.market.upper()}] {signal.ticker} | {direction.upper()} | score={signal.score} | {signal.confidence}\n"
        f"{signal.headline}\n"
        f"Время: {signal.event_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Причины:\n{reasons}"
    )
