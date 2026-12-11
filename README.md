# Secure Notes API

A small multi-user note-taking REST API (STACKIT coding challenge).
Python + FastAPI + SQLite + PyJWT. Each user only ever sees their own notes.

## Run locally

Requires Python 3.10+.

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate      macOS/Linux:  source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000/docs** for interactive Swagger docs.
Click **Authorize**, paste a token (without `Bearer `), and try every endpoint.

The database is a local file `notes.db`, created on first start.

### Run the tests

```bash
pytest -v
```

### Run with Docker (optional)

```bash
docker compose up --build
```

Notes are stored in a Docker volume, so they survive restarts.

## Configuration

| Env variable | Default | Meaning |
| --- | --- | --- |
| `JWT_SECRET` | the challenge secret | HS256 key used to verify tokens |
| `DB_PATH` | `notes.db` | SQLite file location |

## Endpoints

All `/notes` endpoints need `Authorization: Bearer <token>`.

| Method | Path | Body | Success | Errors |
| --- | --- | --- | --- | --- |
| GET | `/health` | – | 200 | – |
| POST | `/notes` | `{"title", "content"}` | 201 + note | 401, 422 |
| GET | `/notes` | – | 200 + list of your notes | 401 |
| GET | `/notes/{id}` | – | 200 + note | 401, 404 |
| PUT | `/notes/{id}` | `{"title", "content"}` | 200 + note | 401, 404, 422 |
| DELETE | `/notes/{id}` | – | 204 | 401, 404 |

A note that belongs to another user returns **404**, the same as one that does not exist,
so users cannot find out which note ids exist.

## Example curl commands (bash / Git Bash)

```bash
ALICE="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyLTEiLCJlbWFpbCI6ImFsaWNlQGV4YW1wbGUuY29tIn0.q3-bOsvHTjPq0CtuJ174WbKuIecGsTrYTU4BXzEC-F8"
BOB="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyLTIiLCJlbWFpbCI6ImJvYkBleGFtcGxlLmNvbSJ9.o96fkJzsbiF1YB7WZOCQPooDq3eVYenHTKaJaBneiII"

# Create
curl -X POST http://127.0.0.1:8000/notes \
  -H "Authorization: Bearer $ALICE" -H "Content-Type: application/json" \
  -d '{"title": "Shopping", "content": "Milk, eggs"}'

# List / get
curl http://127.0.0.1:8000/notes   -H "Authorization: Bearer $ALICE"
curl http://127.0.0.1:8000/notes/1 -H "Authorization: Bearer $ALICE"

# Update
curl -X PUT http://127.0.0.1:8000/notes/1 \
  -H "Authorization: Bearer $ALICE" -H "Content-Type: application/json" \
  -d '{"title": "Groceries", "content": "Bread"}'

# Isolation check: Bob gets 404 for Alice's note
curl -i http://127.0.0.1:8000/notes/1 -H "Authorization: Bearer $BOB"

# Delete
curl -i -X DELETE http://127.0.0.1:8000/notes/1 -H "Authorization: Bearer $ALICE"

# No token -> 401
curl -i http://127.0.0.1:8000/notes
```

### Windows PowerShell

```powershell
$h = @{ Authorization = "Bearer <ALICE_TOKEN>" }
Invoke-RestMethod -Method Post http://127.0.0.1:8000/notes -Headers $h `
  -ContentType "application/json" -Body '{"title":"Shopping","content":"Milk"}'
Invoke-RestMethod http://127.0.0.1:8000/notes -Headers $h
```

## Project structure

```
app/
  main.py        routes (HTTP layer, kept thin)
  auth.py        JWT verification -> user id (FastAPI dependency)
  repository.py  all SQL; every query filtered by owner_id
  database.py    SQLite connection + schema
  schemas.py     Pydantic request/response models (validation)
  config.py      settings from environment variables
tests/           pytest: auth unit tests, repository tests, API tests
```

Request flow: `HTTP request -> auth (verify JWT, get sub) -> route -> repository (SQL with owner_id) -> JSON response`.

## Design decisions

- **Isolation in the data layer:** every SQL query has `WHERE owner_id = ?`, so a route cannot forget it.
- **404 instead of 403** for other users' notes: does not reveal that the note exists.
- **Algorithm pinned to HS256** when decoding: blocks `alg: none` and algorithm-confusion tricks.
- **Parameterized SQL (`?`)** everywhere: no SQL injection.
- **Plain `sqlite3`, no ORM:** small and easy to read for a 3-hour scope.

## Known limitations / future work

Marked with `TODO` in the code:

- Require `JWT_SECRET` from the environment (no default) and use a key of 32+ bytes.
- Require `exp` (expiry) in tokens; check `iss` / `aud`.
- Pagination for `GET /notes`.
- `PATCH` for partial updates.
- Schema migrations (e.g. Alembic) when the table changes.
- Move to PostgreSQL + an ORM if the app grows; repository functions keep that change local.

