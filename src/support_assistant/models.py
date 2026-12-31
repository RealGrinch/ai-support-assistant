"""Shared domain models."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(UTC)


class Language(StrEnum):
    RU = "ru"
    EN = "en"


class FeedbackValue(StrEnum):
    HELPFUL = "helpful"
    NOT_HELPFUL = "not_helpful"


class TicketStatus(StrEnum):
    OPEN = "open"
    CLOSED = "closed"


class DocumentPage(BaseModel):
    """A single extracted page or logical section of a source file."""

    source: str
    page: int
    text: str
    content_type: str


class Chunk(BaseModel):
    """A retrieval unit stored in the vector index."""

    id: str
    text: str
    source: str
    page: int
    chunk_index: int
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievedChunk(BaseModel):
    chunk: Chunk
    score: float


class Citation(BaseModel):
    source: str
    page: int
    score: float
    excerpt: str


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str
    name: str | None = None
    tool_call_id: str | None = None


class ToolCall(BaseModel):
    id: str
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class LLMResponse(BaseModel):
    content: str = ""
    tool_calls: list[ToolCall] = Field(default_factory=list)
    raw: dict[str, Any] = Field(default_factory=dict)


class AgentAnswer(BaseModel):
    text: str
    language: Language
    refused: bool = False
    offer_handoff: bool = False
    citations: list[Citation] = Field(default_factory=list)
    ticket_id: int | None = None
    session_id: str
    confidence: float = 0.0


class DialogRecord(BaseModel):
    id: int | None = None
    session_id: str
    channel: str
    user_id: str | None = None
    role: str
    content: str
    created_at: datetime = Field(default_factory=utc_now)


class TicketRecord(BaseModel):
    id: int | None = None
    session_id: str
    channel: str
    user_id: str | None = None
    username: str | None = None
    reason: str
    summary: str
    question: str
    status: TicketStatus = TicketStatus.OPEN
    created_at: datetime = Field(default_factory=utc_now)


class FeedbackRecord(BaseModel):
    id: int | None = None
    session_id: str
    channel: str
    user_id: str | None = None
    dialog_id: int | None = None
    value: FeedbackValue
    comment: str | None = None
    created_at: datetime = Field(default_factory=utc_now)


class StatsSnapshot(BaseModel):
    dialogs: int
    questions: int
    tickets_open: int
    tickets_total: int
    feedback_helpful: int
    feedback_not_helpful: int
    indexed_chunks: int
