"""FAISS inner-product store over L2-normalized vectors (cosine similarity)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from support_assistant.exceptions import RetrievalError
from support_assistant.models import Chunk, RetrievedChunk


class FaissVectorStore:
    def __init__(self, persist_dir: Path, dimension: int) -> None:
        try:
            import faiss
        except ImportError as exc:  # pragma: no cover
            raise RetrievalError(
                "faiss is not installed. Install the extra: pip install 'support-assistant[faiss]'"
            ) from exc

        self._faiss = faiss
        self._persist_dir = persist_dir
        self._dimension = dimension
        persist_dir.mkdir(parents=True, exist_ok=True)
        self._index_path = persist_dir / "index.faiss"
        self._meta_path = persist_dir / "chunks.json"
        self._chunks: list[Chunk] = []
        self._index = faiss.IndexFlatIP(dimension)
        self._load()

    def reset(self) -> None:
        self._chunks = []
        self._index = self._faiss.IndexFlatIP(self._dimension)
        self._persist()

    def add(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        if not chunks:
            return
        matrix = _normalize(np.asarray(vectors, dtype="float32"))
        self._index.add(matrix)
        self._chunks.extend(chunks)
        self._persist()

    def search(self, vector: list[float], top_k: int) -> list[RetrievedChunk]:
        if not self._chunks:
            return []
        query = _normalize(np.asarray([vector], dtype="float32"))
        scores, indices = self._index.search(query, min(top_k, len(self._chunks)))
        hits: list[RetrievedChunk] = []
        for score, index in zip(scores[0], indices[0], strict=True):
            if index < 0:
                continue
            hits.append(
                RetrievedChunk(
                    chunk=self._chunks[int(index)],
                    score=max(0.0, min(1.0, float(score))),
                )
            )
        return hits

    def count(self) -> int:
        return len(self._chunks)

    def _persist(self) -> None:
        self._faiss.write_index(self._index, str(self._index_path))
        payload = [chunk.model_dump() for chunk in self._chunks]
        self._meta_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    def _load(self) -> None:
        if not self._index_path.exists() or not self._meta_path.exists():
            return
        self._index = self._faiss.read_index(str(self._index_path))
        raw = json.loads(self._meta_path.read_text(encoding="utf-8"))
        self._chunks = [Chunk.model_validate(item) for item in raw]


def _normalize(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return matrix / norms
