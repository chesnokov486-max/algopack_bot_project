from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

import pandas as pd

from algopack_bot.config import load_settings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export signals.db to CSV and Excel for non-technical users."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=1000,
        help="Maximum number of latest signals to export. Default: 1000.",
    )
    parser.add_argument(
        "--ticker",
        type=str,
        default="",
        help="Optional ticker filter, for example SBER.",
    )
    parser.add_argument(
        "--market",
        type=str,
        default="",
        help="Optional market filter, for example eq or fo.",
    )
    parser.add_argument(
        "--min-score",
        type=float,
        default=None,
        help="Optional minimum score filter.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("output") / "exports",
        help="Directory where CSV and XLSX files will be saved.",
    )
    return parser.parse_args()


def build_query(args: argparse.Namespace) -> tuple[str, list]:
    where_clauses: list[str] = []
    params: list = []

    if args.ticker:
        where_clauses.append("UPPER(ticker) = ?")
        params.append(args.ticker.upper())

    if args.market:
        where_clauses.append("LOWER(market) = ?")
        params.append(args.market.lower())

    if args.min_score is not None:
        where_clauses.append("score >= ?")
        params.append(args.min_score)

    where_sql = ""
    if where_clauses:
        where_sql = "WHERE " + " AND ".join(where_clauses)

    query = f"""
        SELECT
            id,
            event_time AS "Время события",
            market AS "Рынок",
            ticker AS "Тикер",
            signal_type AS "Тип сигнала",
            direction AS "Направление",
            score AS "Score",
            confidence AS "Уверенность",
            message AS "Сообщение",
            reasons AS "Причины",
            raw_payload AS "Сырые данные"
        FROM signals
        {where_sql}
        ORDER BY id DESC
        LIMIT ?
    """
    params.append(args.limit)
    return query, params


def export_signals() -> None:
    args = parse_args()
    settings = load_settings()
    db_path = Path(settings.sqlite_path)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    query, params = build_query(args)
    with sqlite3.connect(db_path) as conn:
        frame = pd.read_sql_query(query, conn, params=params)

    if frame.empty:
        print("No rows found for the selected filters.")
        return

    csv_path = args.output_dir / "signals_export.csv"
    xlsx_path = args.output_dir / "signals_export.xlsx"

    frame.to_csv(csv_path, index=False, encoding="utf-8-sig")
    frame.to_excel(xlsx_path, index=False)

    print(f"Rows exported: {len(frame)}")
    print(f"CSV: {csv_path.resolve()}")
    print(f"Excel: {xlsx_path.resolve()}")


if __name__ == "__main__":
    export_signals()
