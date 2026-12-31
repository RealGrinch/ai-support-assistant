"""Build the configured vector store."""

from __future__ import annotations

from support_assistant.config import Settings
from support_assistant.embeddings.base import EmbeddingProvider
from support_assistant.exceptions import ConfigurationError
from support_assistant.vectorstore.base import VectorStore
from support_assistant.vectorstore.memory import MemoryVectorStore


def build_vector_store(settings: Settings, embeddings: EmbeddingProvider) -> VectorStore:
    if settings.vector_store == "memory":
        return MemoryVectorStore()
    if settings.vector_store == "chroma":
        from support_assistant.vectorstore.chroma_store import ChromaVectorStore

        return ChromaVectorStore(settings.chroma_dir, settings.collection_name)
    if settings.vector_store == "faiss":
        from support_assistant.vectorstore.faiss_store import FaissVectorStore

        return FaissVectorStore(settings.faiss_dir, embeddings.dimension)
    raise ConfigurationError(f"Unknown vector store: {settings.vector_store}")
