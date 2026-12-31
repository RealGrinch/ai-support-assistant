"""Build the configured embedding provider."""

from __future__ import annotations

from support_assistant.config import Settings
from support_assistant.embeddings.base import EmbeddingProvider
from support_assistant.embeddings.fake import HashingEmbeddings
from support_assistant.exceptions import ConfigurationError


def build_embeddings(settings: Settings) -> EmbeddingProvider:
    if settings.embedding_provider == "fake":
        return HashingEmbeddings(dimension=settings.fake_embedding_dim)
    if settings.embedding_provider == "fastembed":
        from support_assistant.embeddings.fastembed_provider import FastEmbedProvider

        return FastEmbedProvider(
            model_name=settings.embedding_model,
            cache_dir=settings.embedding_cache_dir,
        )
    raise ConfigurationError(f"Unknown embedding provider: {settings.embedding_provider}")
