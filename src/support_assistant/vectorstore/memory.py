"""In-process vector store used by tests and as a lightweight fallback."""

from __future__ import annotations

from support_assistant.models import Chunk, RetrievedChunk
from support_assistant.vectorstore.similarity import cosine_similarity


class MemoryVectorStore:
    def __init__(self) -> None:
        self._chunks: list[Chunk] = []
        self._vectors: list[list[float]] = []

    def reset(self) -> None:
        self._chunks = []
        self._vectors = []

    def add(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors must have the same length")
        self._chunks.extend(chunks)
        self._vectors.extend(vectors)

    def search(self, vector: list[float], top_k: int) -> list[RetrievedChunk]:
        scored = [
            RetrievedChunk(chunk=chunk, score=cosine_similarity(vector, stored))
            for chunk, stored in zip(self._chunks, self._vectors, strict=True)
        ]
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:top_k]

    def count(self) -> int:
        return len(self._chunks)
