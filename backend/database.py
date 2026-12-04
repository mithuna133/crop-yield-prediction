"""SQLite database initialization and query helpers."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, Iterator, List, Optional

from flask import current_app


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS prediction_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    crop TEXT NOT NULL,
    location TEXT NOT NULL,
    season TEXT NOT NULL,
    input_data TEXT NOT NULL,
    predicted_yield REAL NOT NULL,
    area_hectares REAL NOT NULL,
    expected_production REAL NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_prediction_history_user_id
    ON prediction_history (user_id, created_at DESC);
"""


def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Open a SQLite connection with row dictionary mapping and foreign keys enabled."""
    path = db_path or current_app.config["DATABASE_PATH"]
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: Optional[str] = None) -> Iterator[sqlite3.Connection]:
    """Transactional context manager for SQLite operations."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Optional[str] = None) -> None:
    """Create database tables and indexes if they do not exist."""
    with db_session(db_path) as conn:
        conn.executescript(SCHEMA_SQL)


def create_user(
    name: str, email: str, password_hash: str, db_path: Optional[str] = None
) -> Dict[str, Any]:
    """Insert a new user record and return it without password_hash."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email.lower().strip(), password_hash),
        )
        user_id = cursor.lastrowid
        row = conn.execute(
            "SELECT id, name, email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    return dict(row)


def get_user_by_email(email: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Fetch full user record by email (including password_hash for verification)."""
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT id, name, email, password_hash, created_at FROM users WHERE email = ?",
            (email.lower().strip(),),
        ).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id: int, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Fetch public user profile by user ID."""
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT id, name, email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    return dict(row) if row else None


def save_prediction(
    user_id: int,
    crop: str,
    location: str,
    season: str,
    input_data: Dict[str, Any],
    predicted_yield: float,
    area_hectares: float,
    expected_production: float,
    db_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Persist a prediction history record and return the saved row."""
    serialized_input = json.dumps(input_data)
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO prediction_history (
                user_id, crop, location, season, input_data,
                predicted_yield, area_hectares, expected_production
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                crop,
                location,
                season,
                serialized_input,
                predicted_yield,
                area_hectares,
                expected_production,
            ),
        )
        rec_id = cursor.lastrowid
        row = conn.execute(
            "SELECT * FROM prediction_history WHERE id = ?",
            (rec_id,),
        ).fetchone()
    return _deserialize_prediction_row(dict(row))


def list_predictions_for_user(
    user_id: int, limit: int = 100, db_path: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Return prediction history records belonging to a specific user."""
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM prediction_history
            WHERE user_id = ?
            ORDER BY created_at DESC, id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    return [_deserialize_prediction_row(dict(r)) for r in rows]


def get_prediction_by_id(
    prediction_id: int, user_id: int, db_path: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """Fetch a single prediction record if it belongs to the requesting user."""
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM prediction_history WHERE id = ? AND user_id = ?",
            (prediction_id, user_id),
        ).fetchone()
    return _deserialize_prediction_row(dict(row)) if row else None


def delete_prediction_by_id(
    prediction_id: int, user_id: int, db_path: Optional[str] = None
) -> bool:
    """Delete a prediction record owned by the user; returns True if a row was deleted."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM prediction_history WHERE id = ? AND user_id = ?",
            (prediction_id, user_id),
        )
        return cursor.rowcount > 0


def _deserialize_prediction_row(row: Dict[str, Any]) -> Dict[str, Any]:
    """Parse JSON input_data column safely."""
    try:
        row["input_data"] = json.loads(row["input_data"])
    except (TypeError, ValueError):
        row["input_data"] = {}
    return row
