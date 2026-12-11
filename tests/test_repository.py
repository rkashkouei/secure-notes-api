"""Unit tests for the SQL layer (no HTTP, no JWT)."""

import pytest

from app import database, repository


@pytest.fixture
def conn(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "repo.db"))
    database.init_db()
    connection = database.connect()
    yield connection
    connection.close()


def test_create_and_get(conn):
    note = repository.create_note(conn, "user-1", "Title", "Body")
    assert note["id"] == 1
    assert repository.get_note(conn, "user-1", note["id"]) == note


def test_get_with_wrong_owner_returns_none(conn):
    note = repository.create_note(conn, "user-1", "Title", "Body")
    assert repository.get_note(conn, "user-2", note["id"]) is None


def test_update_and_delete_respect_owner(conn):
    note = repository.create_note(conn, "user-1", "Title", "Body")
    assert repository.update_note(conn, "user-2", note["id"], "X", "Y") is None
    assert repository.delete_note(conn, "user-2", note["id"]) is False
    assert repository.delete_note(conn, "user-1", note["id"]) is True
    assert repository.list_notes(conn, "user-1") == []


def test_sql_injection_in_title_is_stored_as_text(conn):
    evil = "x'); DROP TABLE notes; --"
    note = repository.create_note(conn, "user-1", evil, "Body")
    assert repository.get_note(conn, "user-1", note["id"])["title"] == evil
