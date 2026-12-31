"""HTTP schemas for the website widget."""

from __future__ import annotations

from pydantic import BaseModel, Field

from support_assistant.models import Citation, Language


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    session_id: str | None = None
    language: Language | None = None


class AskResponse(BaseModel):
    answer: str
    language: Language
    refused: bool
    offer_handoff: bool
    sources: list[Citation]
    ticket_id: int | None = None
    session_id: str
    confidence: float


class HealthResponse(BaseModel):
    status: str
    indexed_chunks: int
