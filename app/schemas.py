"""Pydantic request/response models."""

from pydantic import BaseModel, Field


class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(default="", max_length=20000)


class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, max_length=20000)

class NoteOut(BaseModel):
    id: int
    title: str
    content: str
    created_at: str
    updated_at: str


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    model: str | None = Field(default=None, max_length=120)

class AskOut(BaseModel):
    id: int
    question: str
    answer: str
    model: str
    created_at: str


class HealthOut(BaseModel):
    status: str
    ollama_reachable: bool
    ollama_model: str
    database: str
