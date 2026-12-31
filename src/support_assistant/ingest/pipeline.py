"""Ingest documents into the vector store."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from support_assistant.chunking.splitter import TextSplitter, chunk_pages
from support_assistant.embeddings.base import EmbeddingProvider
from support_assistant.ingest.loaders import load_directory
from support_assistant.vectorstore.base import VectorStore


@dataclass(frozen=True)
class IngestReport:
    files: int
    pages: int
    chunks: int


class IngestPipeline:
    def __init__(
        self,
        embeddings: EmbeddingProvider,
        store: VectorStore,
        splitter: TextSplitter,
    ) -> None:
        self._embeddings = embeddings
        self._store = store
        self._splitter = splitter

    def run(self, kb_dir: Path, *, rebuild: bool = True) -> IngestReport:
        pages = load_directory(kb_dir)
        chunks = chunk_pages(pages, self._splitter)
        if rebuild:
            self._store.reset()
        if chunks:
            vectors = self._embeddings.embed_documents([chunk.text for chunk in chunks])
            self._store.add(chunks, vectors)
        sources = {page.source for page in pages}
        return IngestReport(files=len(sources), pages=len(pages), chunks=len(chunks))
