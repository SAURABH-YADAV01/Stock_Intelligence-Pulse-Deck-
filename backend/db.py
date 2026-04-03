from __future__ import annotations

import sqlite3

from data_pipeline import initialize_database

from .config import DB_PATH


def ensure_database() -> None:
    if not DB_PATH.exists():
        initialize_database(DB_PATH)


def load_rows(query: str, params: tuple = ()) -> list[dict]:
    ensure_database()
    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row
        cursor = connection.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]


def load_one(query: str, params: tuple = ()) -> dict | None:
    rows = load_rows(query, params)
    return rows[0] if rows else None
