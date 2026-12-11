"""Shared test setup: a fresh SQLite file per test and the two challenge tokens."""

import pytest
from fastapi.testclient import TestClient

ALICE_TOKEN = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
    "eyJzdWIiOiJ1c2VyLTEiLCJlbWFpbCI6ImFsaWNlQGV4YW1wbGUuY29tIn0."
    "q3-bOsvHTjPq0CtuJ174WbKuIecGsTrYTU4BXzEC-F8"
)
BOB_TOKEN = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
    "eyJzdWIiOiJ1c2VyLTIiLCJlbWFpbCI6ImJvYkBleGFtcGxlLmNvbSJ9."
    "o96fkJzsbiF1YB7WZOCQPooDq3eVYenHTKaJaBneiII"
)
ALICE = {"Authorization": f"Bearer {ALICE_TOKEN}"}
BOB = {"Authorization": f"Bearer {BOB_TOKEN}"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Each test gets its own empty database file -> tests don't affect each other.
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    from app.main import app

    with TestClient(app) as test_client:  # "with" runs the startup (init_db)
        yield test_client
