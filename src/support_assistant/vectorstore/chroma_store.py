"""Persistent ChromaDB vector store."""

from __future__ import annotations

from pathlib import Path

from support_assistant.exceptions import RetrievalError
from support_assistant.models import Chunk, RetrievedChunk
from support_assistant.vectorstore.similarity import similarity_from_chroma_distance


class ChromaVectorStore:
    def __init__(self, persist_dir: Path, collection_name: str) -> None:
        try:
            import chromadb
        except ImportError as exc:  # pragma: no cover
            raise RetrievalError("chromadb is not installed") from exc

        persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(persist_dir))
        self._collection_name = collection_name
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def reset(self) -> None:
        self._client.delete_collection(self._collection_name)
        self._collection = self._client.get_or_create_collection(
            name=self._collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        if not chunks:
            return
        self._collection.upsert(
            ids=[chunk.id for chunk in chunks],
            embeddings=vectors,
            documents=[chunk.text for chunk in chunks],
            metadatas=[
                {
                    "source": chunk.source,
                    "page": chunk.page,
                    "chunk_index": chunk.chunk_index,
                }
                for chunk in chunks
            ],
        )

    def search(self, vector: list[float], top_k: int) -> list[RetrievedChunk]:
        if self.count() == 0:
            return []
        result = self._collection.query(
            query_embeddings=[vector],
            n_results=min(top_k, self.count()),
            include=["documents", "metadatas", "distances"],
        )
        documents = (result.get("documents") or [[]])[0]
        metadatas = (result.get("metadatas") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        ids = (result.get("ids") or [[]])[0]
        hits: list[RetrievedChunk] = []
        for chunk_id, text, metadata, distance in zip(
            ids, documents, metadatas, distances, strict=True
        ):
            metadata = metadata or {}
            hits.append(
                RetrievedChunk(
                    chunk=Chunk(
                        id=str(chunk_id),
                        text=text or "",
                        source=str(metadata.get("source", "unknown")),
                        page=int(metadata.get("page", 1)),
                        chunk_index=int(metadata.get("chunk_index", 0)),
                        metadata=dict(metadata),
                    ),
                    score=similarity_from_chroma_distance(float(distance)),
                )
            )
        return hits

    def count(self) -> int:
        return int(self._collection.count())
