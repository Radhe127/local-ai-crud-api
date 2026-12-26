"""API tests: full CRUD lifecycle and AI Q&A persistence (Ollama stubbed)."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["APP_DB_PATH"] = str(ROOT / "data" / "test_app.db")

from fastapi.testclient import TestClient  # noqa: E402

from app import database  # noqa: E402
from app.main import app  # noqa: E402


def _clean():
    database.init_db()
    with database.connect() as conn:
        conn.execute("DELETE FROM notes")
        conn.execute("DELETE FROM ai_history")


def test_crud_lifecycle():
    _clean()
    with TestClient(app) as client:
        r = client.post("/notes", json={"title": "First", "content": "hello"})
        assert r.status_code == 201
        note = r.json()
        assert note["title"] == "First" and note["id"] > 0

        assert client.get(f"/notes/{note['id']}").json()["content"] == "hello"
        assert len(client.get("/notes").json()) == 1

        r = client.put(f"/notes/{note['id']}", json={"title": "Updated"})
        assert r.status_code == 200
        assert r.json()["title"] == "Updated" and r.json()["content"] == "hello"

        assert client.delete(f"/notes/{note['id']}").status_code == 204
        assert client.get(f"/notes/{note['id']}").status_code == 404
        assert client.delete(f"/notes/{note['id']}").status_code == 404

    _clean()


def test_ai_ask_saves_history(monkeypatch):
    _clean()
    async def fake_ask(question, model=None):
        return f"stub answer to: {question}", model or "llama3.2:1b"

    monkeypatch.setattr("app.main.ask_ollama", fake_ask)
    with TestClient(app) as client:
        r = client.post("/ai/ask", json={"question": "What is FastAPI?"})
        assert r.status_code == 201
        body = r.json()
        assert body["answer"] == "stub answer to: What is FastAPI?"
        assert body["model"] == "llama3.2:1b"
        history = client.get("/ai/history").json()
        assert len(history) == 1 and history[0]["id"] == body["id"]

    _clean()


def test_ai_ask_503_when_ollama_down(monkeypatch):
    _clean()
    async def broken_ask(question, model=None):
        from app.ollama import OllamaUnavailable
        raise OllamaUnavailable("cannot reach local Ollama")

    monkeypatch.setattr("app.main.ask_ollama", broken_ask)
    with TestClient(app) as client:
        r = client.post("/ai/ask", json={"question": "hello"})
        assert r.status_code == 503
        assert "Ollama" in r.json()["detail"]
        assert client.get("/ai/history").json() == []

    _clean()
