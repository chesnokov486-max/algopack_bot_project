from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import List

from dotenv import load_dotenv

load_dotenv()


def _get_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _get_list(name: str, default: str) -> List[str]:
    raw = os.getenv(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    api_key: str
    telegram_bot_token: str
    telegram_chat_id: str
    poll_interval_sec: int
    markets: List[str]
    timezone: str
    sqlite_path: Path
    log_level: str
    watchlist: List[str]
    dedup_window_min: int
    min_score_to_notify: int
    print_to_console: bool



def load_settings() -> Settings:
    api_key = os.getenv("ALGOPACK_API_KEY", "").strip()
    return Settings(
        api_key=api_key,
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", "").strip(),
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", "").strip(),
        poll_interval_sec=int(os.getenv("POLL_INTERVAL_SEC", "60")),
        markets=[m.lower() for m in _get_list("MARKETS", "eq,fo")],
        timezone=os.getenv("TIMEZONE", "Europe/Moscow").strip(),
        sqlite_path=Path(os.getenv("SQLITE_PATH", "data/signals.db")),
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper(),
        watchlist=[w.upper() for w in _get_list("WATCHLIST", "SBER,LKOH,GMKN,VTBR,NLMK,PLZL,YDEX")],
        dedup_window_min=int(os.getenv("DEDUP_WINDOW_MIN", "5")),
        min_score_to_notify=int(os.getenv("MIN_SCORE_TO_NOTIFY", "55")),
        print_to_console=_get_bool("PRINT_TO_CONSOLE", True),
    )
