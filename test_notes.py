"""
Comprehensive test suite for the Notes API.

Uses an in-memory SQLite database so tests run without Docker / Postgres.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db

# ── Test database (SQLite in-memory) ─────────────────────────────────────────

TEST_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def reset_db():
    """Drop and recreate all tables before each test for isolation."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def sample_note(client):
    """Creates a single note and returns the JSON response."""
    response = client.post(
        "/notes",
        json={"title": "Test Note", "content": "Some content here", "tag": "work"},
    )
    assert response.status_code == 201
    return response.json()


# ── Health ────────────────────────────────────────────────────────────────────

class TestHealth:
    def test_root_returns_ok(self, client):
        r = client.get("/")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"


# ── Create ────────────────────────────────────────────────────────────────────

class TestCreateNote:
    def test_create_note_success(self, client):
        r = client.post(
            "/notes",
            json={"title": "My Note", "content": "Hello world", "tag": "general"},
        )
        assert r.status_code == 201
        data = r.json()
        assert data["title"] == "My Note"
        assert data["content"] == "Hello world"
        assert data["tag"] == "general"
        assert "id" in data
        assert "created_at" in data
        assert "updated_at" in data

    def test_create_note_without_tag(self, client):
        r = client.post("/notes", json={"title": "No Tag", "content": "Content"})
        assert r.status_code == 201
        assert r.json()["tag"] is None

    def test_create_note_missing_title(self, client):
        r = client.post("/notes", json={"content": "Missing title"})
        assert r.status_code == 422

    def test_create_note_missing_content(self, client):
        r = client.post("/notes", json={"title": "No content"})
        assert r.status_code == 422

    def test_create_note_empty_title(self, client):
        r = client.post("/notes", json={"title": "", "content": "Content"})
        assert r.status_code == 422

    def test_create_note_title_too_long(self, client):
        r = client.post("/notes", json={"title": "x" * 256, "content": "Content"})
        assert r.status_code == 422

    def test_create_multiple_notes(self, client):
        for i in range(3):
            r = client.post("/notes", json={"title": f"Note {i}", "content": f"Content {i}"})
            assert r.status_code == 201


# ── Read ──────────────────────────────────────────────────────────────────────

class TestGetNote:
    def test_get_existing_note(self, client, sample_note):
        r = client.get(f"/notes/{sample_note['id']}")
        assert r.status_code == 200
        assert r.json()["id"] == sample_note["id"]
        assert r.json()["title"] == sample_note["title"]

    def test_get_nonexistent_note(self, client):
        r = client.get("/notes/9999")
        assert r.status_code == 404
        assert "not found" in r.json()["detail"].lower()

    def test_get_note_invalid_id(self, client):
        r = client.get("/notes/abc")
        assert r.status_code == 422


class TestListNotes:
    def test_list_empty(self, client):
        r = client.get("/notes")
        assert r.status_code == 200
        assert r.json() == []

    def test_list_returns_all_notes(self, client):
        for i in range(5):
            client.post("/notes", json={"title": f"Note {i}", "content": "x"})
        r = client.get("/notes")
        assert r.status_code == 200
        assert len(r.json()) == 5

    def test_list_pagination_skip(self, client):
        for i in range(5):
            client.post("/notes", json={"title": f"Note {i}", "content": "x"})
        r = client.get("/notes?skip=3")
        assert len(r.json()) == 2

    def test_list_pagination_limit(self, client):
        for i in range(10):
            client.post("/notes", json={"title": f"Note {i}", "content": "x"})
        r = client.get("/notes?limit=3")
        assert len(r.json()) == 3

    def test_list_filter_by_tag(self, client):
        client.post("/notes", json={"title": "A", "content": "x", "tag": "alpha"})
        client.post("/notes", json={"title": "B", "content": "x", "tag": "beta"})
        client.post("/notes", json={"title": "C", "content": "x", "tag": "alpha"})

        r = client.get("/notes?tag=alpha")
        assert r.status_code == 200
        results = r.json()
        assert len(results) == 2
        assert all(n["tag"] == "alpha" for n in results)

    def test_list_filter_by_nonexistent_tag(self, client):
        client.post("/notes", json={"title": "A", "content": "x", "tag": "alpha"})
        r = client.get("/notes?tag=ghost")
        assert r.json() == []

    def test_list_invalid_limit(self, client):
        r = client.get("/notes?limit=0")
        assert r.status_code == 422

    def test_list_limit_too_large(self, client):
        r = client.get("/notes?limit=101")
        assert r.status_code == 422


# ── Update ────────────────────────────────────────────────────────────────────

class TestUpdateNote:
    def test_update_title(self, client, sample_note):
        r = client.put(f"/notes/{sample_note['id']}", json={"title": "New Title"})
        assert r.status_code == 200
        assert r.json()["title"] == "New Title"
        assert r.json()["content"] == sample_note["content"]

    def test_update_content(self, client, sample_note):
        r = client.put(f"/notes/{sample_note['id']}", json={"content": "Updated content"})
        assert r.status_code == 200
        assert r.json()["content"] == "Updated content"

    def test_update_tag(self, client, sample_note):
        r = client.put(f"/notes/{sample_note['id']}", json={"tag": "personal"})
        assert r.status_code == 200
        assert r.json()["tag"] == "personal"

    def test_update_clears_tag(self, client, sample_note):
        r = client.put(f"/notes/{sample_note['id']}", json={"tag": None})
        assert r.status_code == 200
        assert r.json()["tag"] is None

    def test_update_all_fields(self, client, sample_note):
        r = client.put(
            f"/notes/{sample_note['id']}",
            json={"title": "T2", "content": "C2", "tag": "t2"},
        )
        assert r.status_code == 200
        data = r.json()
        assert data["title"] == "T2"
        assert data["content"] == "C2"
        assert data["tag"] == "t2"

    def test_update_nonexistent_note(self, client):
        r = client.put("/notes/9999", json={"title": "Ghost"})
        assert r.status_code == 404

    def test_partial_update_preserves_other_fields(self, client, sample_note):
        r = client.put(f"/notes/{sample_note['id']}", json={"title": "Only Title"})
        assert r.json()["content"] == sample_note["content"]
        assert r.json()["tag"] == sample_note["tag"]


# ── Delete ────────────────────────────────────────────────────────────────────

class TestDeleteNote:
    def test_delete_existing_note(self, client, sample_note):
        r = client.delete(f"/notes/{sample_note['id']}")
        assert r.status_code == 204

    def test_delete_removes_note(self, client, sample_note):
        client.delete(f"/notes/{sample_note['id']}")
        r = client.get(f"/notes/{sample_note['id']}")
        assert r.status_code == 404

    def test_delete_nonexistent_note(self, client):
        r = client.delete("/notes/9999")
        assert r.status_code == 404

    def test_delete_idempotency(self, client, sample_note):
        client.delete(f"/notes/{sample_note['id']}")
        r = client.delete(f"/notes/{sample_note['id']}")
        assert r.status_code == 404
