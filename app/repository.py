"""All SQL lives here. Every query is filtered by owner_id.

This is where data isolation is enforced: a note is only found if BOTH its id
AND its owner match. So User A asking for User B's note gets "not found",
exactly like a note that does not exist (the API turns that into 404).
"""

import sqlite3
from datetime import datetime, timezone


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _to_dict(row: sqlite3.Row | None) -> dict | None:
    return dict(row) if row is not None else None


def create_note(conn: sqlite3.Connection, owner_id: str, title: str, content: str) -> dict:
    now = _now()
    with conn:  # commits on success, rolls back on error
        cursor = conn.execute(
            "INSERT INTO notes (owner_id, title, content, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?)",  # "?" placeholders -> no SQL injection
            (owner_id, title, content, now, now),
        )
    return get_note(conn, owner_id, cursor.lastrowid)


def list_notes(conn: sqlite3.Connection, owner_id: str) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM notes WHERE owner_id = ? ORDER BY id",
        (owner_id,),
    ).fetchall()
    # TODO: add pagination (limit/offset) once users have many notes.
    return [dict(row) for row in rows]


def get_note(conn: sqlite3.Connection, owner_id: str, note_id: int) -> dict | None:
    row = conn.execute(
        "SELECT * FROM notes WHERE id = ? AND owner_id = ?",
        (note_id, owner_id),
    ).fetchone()
    return _to_dict(row)


def update_note(
    conn: sqlite3.Connection, owner_id: str, note_id: int, title: str, content: str
) -> dict | None:
    with conn:
        cursor = conn.execute(
            "UPDATE notes SET title = ?, content = ?, updated_at = ? "
            "WHERE id = ? AND owner_id = ?",
            (title, content, _now(), note_id, owner_id),
        )
    if cursor.rowcount == 0:  # no row matched id + owner
        return None
    return get_note(conn, owner_id, note_id)


def delete_note(conn: sqlite3.Connection, owner_id: str, note_id: int) -> bool:
    with conn:
        cursor = conn.execute(
            "DELETE FROM notes WHERE id = ? AND owner_id = ?",
            (note_id, owner_id),
        )
    return cursor.rowcount > 0
