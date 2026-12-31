"""RAG agent with a short tool-calling loop."""

from __future__ import annotations

import uuid

from support_assistant.agent.prompts import (
    SYSTEM_PROMPT,
    format_citations,
    refusal_text,
    user_prompt,
)
from support_assistant.agent.tools import AgentTools
from support_assistant.language import detect_language
from support_assistant.llm.base import TOOL_DEFINITIONS, LLMProvider
from support_assistant.models import AgentAnswer, ChatMessage, DialogRecord, Language
from support_assistant.retriever.retriever import Retriever
from support_assistant.storage.sqlite import SQLiteStorage


class SupportAgent:
    def __init__(
        self,
        llm: LLMProvider,
        retriever: Retriever,
        storage: SQLiteStorage,
        tools: AgentTools,
        *,
        max_steps: int = 4,
        history_limit: int = 8,
    ) -> None:
        self._llm = llm
        self._retriever = retriever
        self._storage = storage
        self._tools = tools
        self._max_steps = max_steps
        self._history_limit = history_limit

    async def ask(
        self,
        question: str,
        *,
        session_id: str | None = None,
        channel: str = "api",
        user_id: str | None = None,
        username: str | None = None,
        language: Language | None = None,
    ) -> AgentAnswer:
        session_id = session_id or str(uuid.uuid4())
        language = language or detect_language(question)
        await self._storage.add_dialog(
            DialogRecord(
                session_id=session_id,
                channel=channel,
                user_id=user_id,
                role="user",
                content=question,
            )
        )

        retrieval = self._retriever.retrieve(question)
        if not retrieval.chunks:
            text = refusal_text(language)
            await self._remember_assistant(session_id, channel, user_id, text)
            return AgentAnswer(
                text=text,
                language=language,
                refused=True,
                offer_handoff=True,
                citations=[],
                session_id=session_id,
                confidence=retrieval.confidence,
            )

        history = await self._history_messages(session_id)
        messages = [
            ChatMessage(role="system", content=SYSTEM_PROMPT),
            *history,
            ChatMessage(
                role="user",
                content=user_prompt(question, retrieval.context_block(), language),
            ),
        ]

        ticket_id: int | None = None
        final_text = ""
        for _ in range(self._max_steps):
            response = await self._llm.complete(messages, tools=TOOL_DEFINITIONS)
            if response.tool_calls:
                messages.append(
                    ChatMessage(role="assistant", content=response.content or "")
                )
                for call in response.tool_calls:
                    result, created = await self._tools.execute(
                        call.name,
                        call.arguments,
                        session_id=session_id,
                        channel=channel,
                        user_id=user_id,
                        username=username,
                        question=question,
                    )
                    if created is not None:
                        ticket_id = created
                    messages.append(
                        ChatMessage(
                            role="tool",
                            name=call.name,
                            tool_call_id=call.id,
                            content=result,
                        )
                    )
                continue
            final_text = response.content.strip()
            break

        if not final_text:
            final_text = refusal_text(language)

        refused = _looks_like_refusal(final_text)
        citations = [] if refused else retrieval.citations()
        citation_lines = "\n".join(
            f"- {item.source}, p.{item.page}" for item in citations
        )
        rendered = final_text + format_citations(language, citation_lines)
        await self._remember_assistant(session_id, channel, user_id, rendered)
        return AgentAnswer(
            text=rendered,
            language=language,
            refused=refused,
            offer_handoff=refused or ticket_id is not None,
            citations=citations,
            ticket_id=ticket_id,
            session_id=session_id,
            confidence=retrieval.confidence,
        )

    async def handoff(
        self,
        *,
        session_id: str,
        channel: str,
        user_id: str | None,
        username: str | None,
        question: str,
        language: Language | None = None,
    ) -> AgentAnswer:
        language = language or detect_language(question)
        ticket = await self._tools.create_ticket(
            session_id=session_id,
            channel=channel,
            user_id=user_id,
            username=username,
            reason="customer pressed Call a manager",
            summary=question,
            question=question,
        )
        if language == Language.RU:
            text = f"Заявка №{ticket.id} создана. Менеджер свяжется с вами в рабочее время."
        else:
            text = f"Ticket #{ticket.id} created. A manager will contact you during business hours."
        await self._remember_assistant(session_id, channel, user_id, text)
        return AgentAnswer(
            text=text,
            language=language,
            refused=False,
            offer_handoff=False,
            ticket_id=ticket.id,
            session_id=session_id,
        )

    async def _history_messages(self, session_id: str) -> list[ChatMessage]:
        if self._history_limit <= 0:
            return []
        records = await self._storage.recent_messages(session_id, self._history_limit + 1)
        # Drop the current user turn that was just stored.
        prior = records[:-1][-self._history_limit :]
        messages: list[ChatMessage] = []
        for record in prior:
            role = "assistant" if record.role == "assistant" else "user"
            messages.append(ChatMessage(role=role, content=record.content))
        return messages

    async def _remember_assistant(
        self,
        session_id: str,
        channel: str,
        user_id: str | None,
        text: str,
    ) -> None:
        await self._storage.add_dialog(
            DialogRecord(
                session_id=session_id,
                channel=channel,
                user_id=user_id,
                role="assistant",
                content=text,
            )
        )


def _looks_like_refusal(text: str) -> bool:
    lowered = text.lower()
    markers = (
        "could not find",
        "not in the company documents",
        "нет ответа",
        "нет достаточно",
        "не наш",
        "недостаточно точного",
        "hand the request",
        "передать обращение",
        "позвать менеджера",
    )
    return any(marker in lowered for marker in markers)
