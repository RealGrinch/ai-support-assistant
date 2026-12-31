"""Composition root."""

from __future__ import annotations

from dataclasses import dataclass, field

from support_assistant.agent.agent import SupportAgent
from support_assistant.agent.tools import AgentTools, TicketNotifier
from support_assistant.chunking.splitter import TextSplitter
from support_assistant.config import Settings, get_settings
from support_assistant.embeddings.base import EmbeddingProvider
from support_assistant.embeddings.factory import build_embeddings
from support_assistant.ingest.pipeline import IngestPipeline
from support_assistant.llm.base import LLMProvider
from support_assistant.llm.factory import build_llm
from support_assistant.retriever.retriever import Retriever
from support_assistant.storage.sqlite import SQLiteStorage
from support_assistant.vectorstore.base import VectorStore
from support_assistant.vectorstore.factory import build_vector_store


@dataclass
class AppContainer:
    settings: Settings
    embeddings: EmbeddingProvider
    store: VectorStore
    retriever: Retriever
    llm: LLMProvider
    storage: SQLiteStorage
    ingest: IngestPipeline
    tools: AgentTools
    agent: SupportAgent
    _notifier: TicketNotifier | None = field(default=None, repr=False)

    def set_ticket_notifier(self, notifier: TicketNotifier | None) -> None:
        self._notifier = notifier
        self.tools._notifier = notifier

    async def aclose(self) -> None:
        await self.llm.aclose()


async def build_container(
    settings: Settings | None = None,
    *,
    embeddings: EmbeddingProvider | None = None,
    store: VectorStore | None = None,
    llm: LLMProvider | None = None,
    ingest_on_start: bool = True,
) -> AppContainer:
    settings = settings or get_settings()
    settings.ensure_data_dirs()
    embeddings = embeddings or build_embeddings(settings)
    store = store or build_vector_store(settings, embeddings)
    llm = llm or build_llm(settings)
    storage = SQLiteStorage(settings.sqlite_path)
    await storage.initialize()
    splitter = TextSplitter(settings.chunk_size, settings.chunk_overlap)
    ingest = IngestPipeline(embeddings, store, splitter)
    retriever = Retriever(
        embeddings,
        store,
        top_k=settings.retrieval_top_k,
        threshold=settings.confidence_threshold,
    )
    if ingest_on_start and store.count() == 0 and settings.kb_dir.exists():
        ingest.run(settings.kb_dir, rebuild=True)
    tools = AgentTools(retriever, storage)
    agent = SupportAgent(
        llm,
        retriever,
        storage,
        tools,
        max_steps=settings.agent_max_steps,
        history_limit=settings.max_history_messages,
    )
    return AppContainer(
        settings=settings,
        embeddings=embeddings,
        store=store,
        retriever=retriever,
        llm=llm,
        storage=storage,
        ingest=ingest,
        tools=tools,
        agent=agent,
    )
