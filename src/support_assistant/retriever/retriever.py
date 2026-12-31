"""Top-k retriever with a confidence score."""

from __future__ import annotations

import re
from dataclasses import dataclass

from support_assistant.embeddings.base import EmbeddingProvider
from support_assistant.models import Citation, RetrievedChunk
from support_assistant.vectorstore.base import VectorStore

_TOKEN_RE = re.compile(r"[a-zA-Zа-яА-ЯёЁ0-9]+", re.UNICODE)
_STOPWORDS = {
    "the",
    "and",
    "for",
    "you",
    "your",
    "how",
    "what",
    "when",
    "does",
    "have",
    "with",
    "this",
    "that",
    "from",
    "are",
    "was",
    "can",
    "или",
    "для",
    "как",
    "что",
    "это",
    "есть",
    "при",
    "на",
    "по",
    "из",
}


@dataclass(frozen=True)
class RetrievalResult:
    chunks: list[RetrievedChunk]
    confidence: float

    @property
    def is_confident(self) -> bool:
        return bool(self.chunks)

    def citations(self, excerpt_chars: int = 220) -> list[Citation]:
        citations: list[Citation] = []
        seen: set[tuple[str, int]] = set()
        for item in self.chunks:
            key = (item.chunk.source, item.chunk.page)
            if key in seen:
                continue
            seen.add(key)
            excerpt = item.chunk.text.strip().replace("\n", " ")
            if len(excerpt) > excerpt_chars:
                excerpt = excerpt[: excerpt_chars - 1].rstrip() + "…"
            citations.append(
                Citation(
                    source=item.chunk.source,
                    page=item.chunk.page,
                    score=round(item.score, 4),
                    excerpt=excerpt,
                )
            )
        return citations

    def context_block(self) -> str:
        blocks: list[str] = []
        for index, item in enumerate(self.chunks, start=1):
            blocks.append(
                f"[{index}] source={item.chunk.source} page={item.chunk.page} "
                f"score={item.score:.3f}\n{item.chunk.text}"
            )
        return "\n\n".join(blocks)


class Retriever:
    def __init__(
        self,
        embeddings: EmbeddingProvider,
        store: VectorStore,
        top_k: int = 4,
        threshold: float = 0.35,
    ) -> None:
        self._embeddings = embeddings
        self._store = store
        self._top_k = top_k
        self._threshold = threshold

    def retrieve(self, query: str) -> RetrievalResult:
        vector = self._embeddings.embed_query(query)
        hits = self._store.search(vector, self._top_k)
        query_tokens = _content_tokens(query)
        confident = [
            hit
            for hit in hits
            if hit.score >= self._threshold and _overlaps(query_tokens, hit.chunk.text)
        ]
        confidence = confident[0].score if confident else (hits[0].score if hits else 0.0)
        return RetrievalResult(chunks=confident, confidence=confidence)

    def indexed_chunks(self) -> int:
        return self._store.count()


def _content_tokens(text: str) -> set[str]:
    return {
        token
        for token in _TOKEN_RE.findall(text.lower())
        if len(token) >= 3 and token not in _STOPWORDS
    }


def _overlaps(query_tokens: set[str], text: str) -> bool:
    if not query_tokens:
        return True
    return bool(query_tokens & _content_tokens(text))
