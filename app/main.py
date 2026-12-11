"""HTTP layer: the routes. Kept thin on purpose.

Each route:
  1. gets the user id from the JWT     (Depends(get_current_user_id))
  2. gets a database connection         (Depends(get_db))
  3. calls one repository function      (all SQL is in repository.py)
  4. turns "not found" into HTTP 404

Run:  uvicorn app.main:app --reload     ->  http://127.0.0.1:8000/docs
"""

import sqlite3
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Response, status

from app import repository
from app.auth import get_current_user_id
from app.database import get_db, init_db
from app.schemas import NoteIn, NoteOut


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # runs once at startup: create the table if needed
    yield


app = FastAPI(title="Secure Notes API", version="1.0.0", lifespan=lifespan)


def _not_found() -> HTTPException:
    # Same answer for "does not exist" and "belongs to someone else", so
    # users cannot discover which note ids exist.
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")


@app.get("/health", tags=["meta"])
def health() -> dict:
    """No auth. Useful for Docker / load balancer health checks."""
    return {"status": "ok"}


@app.post("/notes", response_model=NoteOut, status_code=status.HTTP_201_CREATED, tags=["notes"])
def create_note(
    note: NoteIn,
    user_id: str = Depends(get_current_user_id),
    conn: sqlite3.Connection = Depends(get_db),
):
    return repository.create_note(conn, user_id, note.title, note.content)


@app.get("/notes", response_model=list[NoteOut], tags=["notes"])
def list_notes(
    user_id: str = Depends(get_current_user_id),
    conn: sqlite3.Connection = Depends(get_db),
):
    return repository.list_notes(conn, user_id)


@app.get("/notes/{note_id}", response_model=NoteOut, tags=["notes"])
def get_note(
    note_id: int,
    user_id: str = Depends(get_current_user_id),
    conn: sqlite3.Connection = Depends(get_db),
):
    note = repository.get_note(conn, user_id, note_id)
    if note is None:
        raise _not_found()
    return note


@app.put("/notes/{note_id}", response_model=NoteOut, tags=["notes"])
def update_note(
    note_id: int,
    note: NoteIn,
    user_id: str = Depends(get_current_user_id),
    conn: sqlite3.Connection = Depends(get_db),
):
    # PUT = full replace: title and content are both sent.
    # TODO: add PATCH for partial updates if clients need it.
    updated = repository.update_note(conn, user_id, note_id, note.title, note.content)
    if updated is None:
        raise _not_found()
    return updated


@app.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["notes"])
def delete_note(
    note_id: int,
    user_id: str = Depends(get_current_user_id),
    conn: sqlite3.Connection = Depends(get_db),
):
    if not repository.delete_note(conn, user_id, note_id):
        raise _not_found()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
