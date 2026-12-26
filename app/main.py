"""FastAPI application: notes CRUD + local Ollama Q&A + systemd-ready lifespan."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, status

from . import config, database
from .ollama import OllamaUnavailable, ask_ollama, ollama_reachable
from .schemas import (
    AskOut,
    AskRequest,
    HealthOut,
    NoteCreate,
    NoteOut,
    NoteUpdate,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    database.init_db()
    yield


app = FastAPI(
    title="Local AI-Powered CRUD API",
    description="FastAPI + SQLite CRUD with a local Llama model via Ollama.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/", tags=["root"])
def root():
    return {
        "service": "local-ai-crud-api",
        "docs": "/docs",
        "health": "/health",
        "resources": ["/notes", "/ai/ask", "/ai/history"],
    }


@app.get("/health", response_model=HealthOut, tags=["health"])
async def health():
    return HealthOut(
        status="ok",
        ollama_reachable=await ollama_reachable(),
        ollama_model=config.OLLAMA_MODEL,
        database=str(config.DB_PATH),
    )


# --- CRUD: notes ---------------------------------------------------------

@app.post("/notes", response_model=NoteOut, status_code=status.HTTP_201_CREATED, tags=["notes"])
def create_note(payload: NoteCreate):
    return database.create_note(payload.title.strip(), payload.content)


@app.get("/notes", response_model=list[NoteOut], tags=["notes"])
def list_notes(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    return database.list_notes(limit=limit, offset=offset)


@app.get("/notes/{note_id}", response_model=NoteOut, tags=["notes"])
def get_note(note_id: int):
    note = database.get_note(note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@app.put("/notes/{note_id}", response_model=NoteOut, tags=["notes"])
def update_note(note_id: int, payload: NoteUpdate):
    title = payload.title.strip() if payload.title is not None else None
    note = database.update_note(note_id, title, payload.content)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@app.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["notes"])
def delete_note(note_id: int):
    if not database.delete_note(note_id):
        raise HTTPException(status_code=404, detail="Note not found")
    return None


# --- Local AI: Ollama ----------------------------------------------------

@app.post("/ai/ask", response_model=AskOut, status_code=status.HTTP_201_CREATED, tags=["ai"])
async def ai_ask(payload: AskRequest):
    try:
        answer, model = await ask_ollama(payload.question.strip(), payload.model)
    except OllamaUnavailable as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
            headers={"X-Hint": "Install Ollama and run: ollama pull llama3.2:1b"},
        ) from exc
    return database.save_ai_answer(payload.question.strip(), answer, model)


@app.get("/ai/history", response_model=list[AskOut], tags=["ai"])
def ai_history(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    return database.list_ai_history(limit=limit, offset=offset)
