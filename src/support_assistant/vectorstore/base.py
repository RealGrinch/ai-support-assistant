"""Vector store protocol."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from support_assistant.models import Chunk, RetrievedChunk


@runtime_checkable
class VectorStore(Protocol):
    def reset(self) -> None: ...

    def add(self, chunks: list[Chunk], vectors: list[list[float]]) -> None: ...

    def search(self, vector: list[float], top_k: int) -> list[RetrievedChunk]: ...

    def count(self) -> int: ...
