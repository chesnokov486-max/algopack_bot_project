from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass
class Settings:
    api_key: str
    watchlist: list[str]
    markets: list[str]
    poll_interval_sec: int
    min_score_to_notify: float
    dedup_window_min: int
    telegram_bot_token: str
    telegram_chat_id: str
    print_to_console: bool
    sqlite_path: str
    log_level: str


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _split_csv(value: str | None, default: list[str]) -> list[str]:
    if not value:
        return default
    return [x.strip() for x in value.split(",") if x.strip()]


def load_settings() -> Settings:
    base_dir = Path(__file__).resolve().parent.parent
    env_path = base_dir / ".env"

    load_dotenv(dotenv_path=env_path, override=False)
    load_dotenv(override=False)

    default_db = str(base_dir / "data" / "signals.db")
    poll_interval_raw = os.getenv("POLL_INTERVAL_SEC") or os.getenv("REQUEST_INTERVAL") or "60"

    return Settings(
        api_key=os.getenv("ALGOPACK_API_KEY", "").strip(),
        watchlist=[x.upper() for x in _split_csv(
            os.getenv("WATCHLIST"),
            ["SBER", "LKOH", "GMKN", "VTBR", "NLMK", "PLZL", "YDEX", "TRNFP", "SI", "RI", "MX"],
        )],
        markets=[x.lower() for x in _split_csv(os.getenv("MARKETS"), ["eq", "fo"])],
        poll_interval_sec=int(poll_interval_raw),
        min_score_to_notify=float(os.getenv("MIN_SCORE_TO_NOTIFY", "55")),
        dedup_window_min=int(os.getenv("DEDUP_WINDOW_MIN", "5")),
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", "").strip(),
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", "").strip(),
        print_to_console=_as_bool(os.getenv("PRINT_TO_CONSOLE", "true"), True),
        sqlite_path=os.getenv("SQLITE_PATH", default_db).strip() or default_db,
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper(),
    )
