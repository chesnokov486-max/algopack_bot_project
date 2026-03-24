from __future__ import annotations

import io
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

from algopack_bot.config import load_settings


st.set_page_config(page_title="AlgoPack Signals Viewer", layout="wide")


@st.cache_data(ttl=10)
def load_frame(db_path: str) -> pd.DataFrame:
    query = """
        SELECT
            id,
            event_time,
            market,
            ticker,
            signal_type,
            direction,
            score,
            confidence,
            message,
            reasons,
            raw_payload
        FROM signals
        ORDER BY id DESC
    """
    with sqlite3.connect(db_path) as conn:
        frame = pd.read_sql_query(query, conn)
    return frame


def main() -> None:
    settings = load_settings()
    db_path = Path(settings.sqlite_path)

    st.title("AlgoPack Signals Viewer")
    st.caption(f"Database: {db_path.resolve()}")

    if not db_path.exists():
        st.error("signals.db not found. Start the bot first so it can create and fill the database.")
        return

    frame = load_frame(str(db_path))
    if frame.empty:
        st.info("No signals in the database yet.")
        return

    frame["event_time"] = pd.to_datetime(frame["event_time"], errors="coerce")
    frame["score"] = pd.to_numeric(frame["score"], errors="coerce")

    st.sidebar.header("Filters")

    markets = sorted(frame["market"].dropna().astype(str).unique().tolist())
    selected_markets = st.sidebar.multiselect("Markets", markets, default=markets)

    tickers = sorted(frame["ticker"].dropna().astype(str).unique().tolist())
    selected_tickers = st.sidebar.multiselect("Tickers", tickers, default=[])

    signal_types = sorted(frame["signal_type"].dropna().astype(str).unique().tolist())
    selected_signal_types = st.sidebar.multiselect(
        "Signal types",
        signal_types,
        default=[],
    )

    confidence_values = sorted(frame["confidence"].dropna().astype(str).unique().tolist())
    selected_confidence = st.sidebar.multiselect(
        "Confidence",
        confidence_values,
        default=confidence_values,
    )

    min_score, max_score = st.sidebar.slider(
        "Score range",
        min_value=float(frame["score"].min()),
        max_value=float(frame["score"].max()),
        value=(float(frame["score"].min()), float(frame["score"].max())),
    )

    text_query = st.sidebar.text_input("Search in message or reasons")
    row_limit = st.sidebar.number_input("Rows to show", min_value=10, max_value=5000, value=200, step=10)

    filtered = frame.copy()
    if selected_markets:
        filtered = filtered[filtered["market"].isin(selected_markets)]
    if selected_tickers:
        filtered = filtered[filtered["ticker"].isin(selected_tickers)]
    if selected_signal_types:
        filtered = filtered[filtered["signal_type"].isin(selected_signal_types)]
    if selected_confidence:
        filtered = filtered[filtered["confidence"].isin(selected_confidence)]

    filtered = filtered[filtered["score"].between(min_score, max_score)]

    if text_query:
        mask = (
            filtered["message"].fillna("").str.contains(text_query, case=False, regex=False)
            | filtered["reasons"].fillna("").str.contains(text_query, case=False, regex=False)
            | filtered["raw_payload"].fillna("").str.contains(text_query, case=False, regex=False)
        )
        filtered = filtered[mask]

    shown = filtered.head(int(row_limit))

    col1, col2, col3 = st.columns(3)
    col1.metric("Rows found", len(filtered))
    col2.metric("Tickers", shown["ticker"].nunique())
    col3.metric("Avg score", round(float(shown["score"].mean()), 2) if not shown.empty else 0.0)

    excel_buffer = io.BytesIO()
    filtered.to_excel(excel_buffer, index=False)
    excel_buffer.seek(0)

    st.download_button(
        label="Download filtered XLSX",
        data=excel_buffer.getvalue(),
        file_name="signals_filtered.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

    st.dataframe(
        shown,
        width="stretch",
        hide_index=True,
        column_config={
            "message": st.column_config.TextColumn("message", width="large"),
            "reasons": st.column_config.TextColumn("reasons", width="medium"),
            "raw_payload": st.column_config.TextColumn("raw_payload", width="large"),
        },
    )


if __name__ == "__main__":
    main()
