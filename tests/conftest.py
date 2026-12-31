"""Shared fixtures: fake embeddings, fake LLM, isolated SQLite."""

from __future__ import annotations

from pathlib import Path

import pytest

from support_assistant.config import Settings
from support_assistant.container import AppContainer, build_container
from support_assistant.embeddings.fake import HashingEmbeddings
from support_assistant.llm.fake import FakeLLM

ROOT = Path(__file__).resolve().parents[1]
KB_DIR = ROOT / "examples" / "kb"


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=tmp_path / "data",
        kb_dir=KB_DIR,
        sqlite_path=tmp_path / "assistant.db",
        chroma_dir=tmp_path / "chroma",
        faiss_dir=tmp_path / "faiss",
        embedding_cache_dir=tmp_path / "models",
        embedding_provider="fake",
        vector_store="memory",
        llm_provider="fake",
        confidence_threshold=0.12,
        retrieval_top_k=4,
        chunk_size=500,
        chunk_overlap=80,
        telegram_admin_ids=[1001],
        _env_file=None,
    )


@pytest.fixture
async def container(settings: Settings) -> AppContainer:
    built = await build_container(
        settings,
        embeddings=HashingEmbeddings(dimension=64),
        llm=FakeLLM(),
        ingest_on_start=True,
    )
    try:
        yield built
    finally:
        await built.aclose()
