from __future__ import annotations

from typing import Any, Dict, Iterable, List, Tuple


ISS_TABLE_KEYS_PRIORITY = [
    "megaalerts",
    "alerts",
    "obstats",
    "tradestats",
    "orderstats",
    "futoi",
    "data",
    "securities",
]


def extract_table(payload: Dict[str, Any]) -> Tuple[str, List[Dict[str, Any]]]:
    if not isinstance(payload, dict):
        return "", []

    for key in ISS_TABLE_KEYS_PRIORITY:
        table = payload.get(key)
        rows = _rows_from_table(table)
        if rows:
            return key, rows

    for key, value in payload.items():
        rows = _rows_from_table(value)
        if rows:
            return key, rows

    return "", []



def _rows_from_table(table: Any) -> List[Dict[str, Any]]:
    if not isinstance(table, dict):
        return []

    columns = table.get("columns")
    data = table.get("data")

    if isinstance(columns, list) and isinstance(data, list):
        rows: List[Dict[str, Any]] = []
        for row in data:
            if isinstance(row, list):
                rows.append({str(columns[i]): row[i] for i in range(min(len(columns), len(row)))})
            elif isinstance(row, dict):
                rows.append(row)
        return rows

    if isinstance(data, list) and all(isinstance(row, dict) for row in data):
        return data

    return []



def first_present(row: Dict[str, Any], candidates: Iterable[str], default: Any = None) -> Any:
    lowered = {str(k).lower(): v for k, v in row.items()}
    for candidate in candidates:
        candidate_l = candidate.lower()
        if candidate_l in lowered:
            return lowered[candidate_l]
    return default
