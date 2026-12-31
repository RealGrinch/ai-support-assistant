"""Agent tools: knowledge-base search and manager handoff."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from support_assistant.models import TicketRecord
from support_assistant.retriever.retriever import Retriever
from support_assistant.storage.sqlite import SQLiteStorage

TicketNotifier = Callable[[TicketRecord], Awaitable[None]]


class AgentTools:
    def __init__(
        self,
        retriever: Retriever,
        storage: SQLiteStorage,
        notifier: TicketNotifier | None = None,
    ) -> None:
        self._retriever = retriever
        self._storage = storage
        self._notifier = notifier

    async def execute(
        self,
        name: str,
        arguments: dict[str, Any],
        *,
        session_id: str,
        channel: str,
        user_id: str | None,
        username: str | None,
        question: str,
    ) -> tuple[str, int | None]:
        if name == "search_knowledge_base":
            query = str(arguments.get("query") or question)
            result = self._retriever.retrieve(query)
            if not result.chunks:
                return "No relevant passages found.", None
            return result.context_block(), None
        if name == "create_ticket":
            ticket = await self.create_ticket(
                session_id=session_id,
                channel=channel,
                user_id=user_id,
                username=username,
                reason=str(arguments.get("reason") or "customer requested a manager"),
                summary=str(arguments.get("summary") or question),
                question=question,
            )
            return f"Ticket #{ticket.id} created for a human manager.", ticket.id
        return f"Unknown tool: {name}", None

    async def create_ticket(
        self,
        *,
        session_id: str,
        channel: str,
        user_id: str | None,
        username: str | None,
        reason: str,
        summary: str,
        question: str,
    ) -> TicketRecord:
        ticket = await self._storage.create_ticket(
            TicketRecord(
                session_id=session_id,
                channel=channel,
                user_id=user_id,
                username=username,
                reason=reason,
                summary=summary,
                question=question,
            )
        )
        if self._notifier is not None:
            await self._notifier(ticket)
        return ticket
