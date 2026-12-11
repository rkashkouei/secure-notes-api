"""SQLite setup: create the table and hand out one connection per request."""

import sqlite3
from collections.abc import Iterator

from app.config import get_db_path

SCHEMA = """
CREATE TABLE IF NOT EXISTS notes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id   TEXT    NOT NULL,   -- the JWT "sub", e.g. "user-1"
    title      TEXT    NOT NULL,
    content    TEXT    NOT NULL,
    created_at TEXT    NOT NULL,   -- ISO 8601, UTC
    updated_at TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_notes_owner_id ON notes (owner_id);
"""


def connect() -> sqlite3.Connection:
    # check_same_thread=False: FastAPI may run the dependency and the endpoint
    # in different worker threads. That is safe here because each request gets
    # its own connection, which is never shared between requests.
    conn = sqlite3.connect(get_db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row  # rows behave like dicts: row["title"]
    return conn


def init_db() -> None:
    """Create tables if they don't exist. Safe to call many times."""
    conn = connect()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()
    # TODO: for schema changes later, use a migration tool (e.g. Alembic or
    # simple numbered SQL files) instead of editing SCHEMA.


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency: open a connection, give it to the endpoint, close it."""
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()
