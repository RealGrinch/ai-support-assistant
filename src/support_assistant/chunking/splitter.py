"""Recursive character splitter with overlap and source metadata."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Sequence

from support_assistant.models import Chunk, DocumentPage

_SEPARATORS: tuple[str, ...] = ("\n\n", "\n", ". ", "! ", "? ", "; ", " ", "")


class TextSplitter:
    """Split text into overlapping windows, preferring paragraph and sentence breaks."""

    def __init__(self, chunk_size: int = 800, chunk_overlap: int = 120) -> None:
        if chunk_size < 1:
            raise ValueError("chunk_size must be positive")
        if chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be >= 0 and < chunk_size")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split_text(self, text: str) -> list[str]:
        cleaned = text.strip()
        if not cleaned:
            return []
        pieces = self._split_recursive(cleaned, _SEPARATORS)
        return self._merge(pieces)

    def _split_recursive(self, text: str, separators: Sequence[str]) -> list[str]:
        if len(text) <= self.chunk_size:
            return [text]
        separator = separators[0]
        rest = separators[1:] if len(separators) > 1 else ("",)
        if separator:
            parts = text.split(separator)
        else:
            return [
                text[index : index + self.chunk_size]
                for index in range(0, len(text), self.chunk_size)
            ]

        chunks: list[str] = []
        current = ""
        for part in parts:
            candidate = part if not current else f"{current}{separator}{part}"
            if len(candidate) <= self.chunk_size:
                current = candidate
                continue
            if current:
                chunks.extend(self._split_recursive(current, rest))
            if len(part) > self.chunk_size:
                chunks.extend(self._split_recursive(part, rest))
                current = ""
            else:
                current = part
        if current:
            if len(current) > self.chunk_size:
                chunks.extend(self._split_recursive(current, rest))
            else:
                chunks.append(current)
        return [chunk.strip() for chunk in chunks if chunk.strip()]

    def _merge(self, pieces: Iterable[str]) -> list[str]:
        merged: list[str] = []
        buffer = ""
        for piece in pieces:
            if not buffer:
                buffer = piece
                continue
            joined = f"{buffer} {piece}".strip()
            if len(joined) <= self.chunk_size:
                buffer = joined
            else:
                merged.append(buffer)
                overlap = buffer[-self.chunk_overlap :] if self.chunk_overlap else ""
                buffer = f"{overlap} {piece}".strip() if overlap else piece
        if buffer:
            merged.append(buffer)
        return merged


def chunk_id(source: str, page: int, index: int, text: str) -> str:
    digest = hashlib.sha1(f"{source}:{page}:{index}:{text}".encode()).hexdigest()[:16]
    return f"{digest}"


def chunk_pages(
    pages: Sequence[DocumentPage],
    splitter: TextSplitter,
) -> list[Chunk]:
    chunks: list[Chunk] = []
    for page in pages:
        for index, text in enumerate(splitter.split_text(page.text)):
            chunks.append(
                Chunk(
                    id=chunk_id(page.source, page.page, index, text),
                    text=text,
                    source=page.source,
                    page=page.page,
                    chunk_index=index,
                    metadata={
                        "source": page.source,
                        "page": page.page,
                        "chunk_index": index,
                        "content_type": page.content_type,
                    },
                )
            )
    return chunks
