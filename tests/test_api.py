"""End-to-end tests through HTTP: CRUD, user isolation, auth and validation."""

from tests.conftest import ALICE, BOB


def create(client, headers, title="Shopping", content="Milk, eggs"):
    response = client.post("/notes", json={"title": title, "content": content}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


# ---------- CRUD (happy path) ----------

def test_full_crud_flow(client):
    note = create(client, ALICE)
    assert note["title"] == "Shopping"
    assert "owner_id" not in note  # internal field is not exposed

    assert client.get("/notes", headers=ALICE).json() == [note]
    assert client.get(f"/notes/{note['id']}", headers=ALICE).json() == note

    updated = client.put(
        f"/notes/{note['id']}", json={"title": "Groceries", "content": "Bread"}, headers=ALICE
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Groceries"
    assert updated.json()["created_at"] == note["created_at"]

    assert client.delete(f"/notes/{note['id']}", headers=ALICE).status_code == 204
    assert client.get(f"/notes/{note['id']}", headers=ALICE).status_code == 404


# ---------- Isolation: Bob must never touch Alice's notes ----------

def test_users_only_see_their_own_notes(client):
    create(client, ALICE, title="Alice note")
    create(client, BOB, title="Bob note")

    assert [n["title"] for n in client.get("/notes", headers=ALICE).json()] == ["Alice note"]
    assert [n["title"] for n in client.get("/notes", headers=BOB).json()] == ["Bob note"]


def test_other_user_cannot_read_update_or_delete(client):
    note_id = create(client, ALICE)["id"]

    assert client.get(f"/notes/{note_id}", headers=BOB).status_code == 404
    assert client.put(
        f"/notes/{note_id}", json={"title": "hacked", "content": ""}, headers=BOB
    ).status_code == 404
    assert client.delete(f"/notes/{note_id}", headers=BOB).status_code == 404

    # Alice's note is unchanged.
    assert client.get(f"/notes/{note_id}", headers=ALICE).json()["title"] == "Shopping"


# ---------- Authentication ----------

def test_missing_token_returns_401(client):
    assert client.get("/notes").status_code == 401


def test_invalid_token_returns_401(client):
    response = client.get("/notes", headers={"Authorization": "Bearer abc.def.ghi"})
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_wrong_scheme_returns_401(client):
    assert client.get("/notes", headers={"Authorization": "Basic abc"}).status_code == 401


def test_health_needs_no_token(client):
    assert client.get("/health").json() == {"status": "ok"}


# ---------- Validation ----------

def test_empty_title_is_rejected(client):
    response = client.post("/notes", json={"title": "   ", "content": "x"}, headers=ALICE)
    assert response.status_code == 422


def test_missing_title_is_rejected(client):
    assert client.post("/notes", json={"content": "x"}, headers=ALICE).status_code == 422


def test_unknown_note_returns_404(client):
    assert client.get("/notes/999", headers=ALICE).status_code == 404


def test_non_integer_id_returns_422(client):
    assert client.get("/notes/abc", headers=ALICE).status_code == 422
