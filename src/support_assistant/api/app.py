"""FastAPI application for website widget integration."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from support_assistant.api.schemas import AskRequest, AskResponse, HealthResponse
from support_assistant.container import AppContainer, build_container


def create_app(container: AppContainer | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        owned = getattr(app.state, "container", None) is None
        if owned:
            app.state.container = await build_container()
        try:
            yield
        finally:
            if owned:
                await app.state.container.aclose()

    app = FastAPI(
        title="Cedar Lane Support Assistant",
        description="Demo RAG endpoint for a website support widget.",
        version="0.1.0",
        lifespan=lifespan,
    )
    if container is not None:
        app.state.container = container

    @app.get("/health", response_model=HealthResponse)
    async def health() -> HealthResponse:
        current: AppContainer = app.state.container
        return HealthResponse(status="ok", indexed_chunks=current.retriever.indexed_chunks())

    @app.post("/ask", response_model=AskResponse)
    async def ask(payload: AskRequest) -> AskResponse:
        current: AppContainer = app.state.container
        result = await current.agent.ask(
            payload.question,
            session_id=payload.session_id,
            channel="api",
            language=payload.language,
        )
        return AskResponse(
            answer=result.text,
            language=result.language,
            refused=result.refused,
            offer_handoff=result.offer_handoff,
            sources=result.citations,
            ticket_id=result.ticket_id,
            session_id=result.session_id,
            confidence=result.confidence,
        )

    return app
