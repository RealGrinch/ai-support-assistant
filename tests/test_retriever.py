from pathlib import Path

from support_assistant.chunking.splitter import TextSplitter
from support_assistant.embeddings.fake import HashingEmbeddings
from support_assistant.ingest.pipeline import IngestPipeline
from support_assistant.retriever.retriever import Retriever
from support_assistant.vectorstore.memory import MemoryVectorStore

KB_DIR = Path(__file__).resolve().parents[1] / "examples" / "kb"


def test_retriever_finds_returns_policy() -> None:
    embeddings = HashingEmbeddings()
    store = MemoryVectorStore()
    IngestPipeline(embeddings, store, TextSplitter(500, 80)).run(KB_DIR)
    retriever = Retriever(embeddings, store, top_k=4, threshold=0.12)
    result = retriever.retrieve("How many days do I have to return an item?")
    assert result.chunks
    joined = " ".join(hit.chunk.text.lower() for hit in result.chunks)
    assert "14" in joined or "return" in joined
    assert result.confidence >= 0.12


def test_retriever_rejects_unrelated_query() -> None:
    embeddings = HashingEmbeddings()
    store = MemoryVectorStore()
    IngestPipeline(embeddings, store, TextSplitter(500, 80)).run(KB_DIR)
    retriever = Retriever(embeddings, store, top_k=3, threshold=0.85)
    result = retriever.retrieve("quantum banana spaceship tax audit")
    assert result.chunks == []
