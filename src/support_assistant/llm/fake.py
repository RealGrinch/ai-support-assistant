"""Deterministic LLM used by tests. Never talks to the network."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from support_assistant.language import detect_language
from support_assistant.models import ChatMessage, Language, LLMResponse, ToolCall

Handler = Callable[[list[ChatMessage], list[dict[str, Any]] | None], LLMResponse]


class FakeLLM:
    def __init__(
        self,
        handler: Handler | None = None,
        scripted: list[LLMResponse] | None = None,
    ) -> None:
        self._handler = handler or default_handler
        self._scripted = list(scripted or [])
        self.calls: list[list[ChatMessage]] = []

    async def complete(
        self,
        messages: list[ChatMessage],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        self.calls.append(messages)
        if self._scripted:
            return self._scripted.pop(0)
        return self._handler(messages, tools)

    async def aclose(self) -> None:
        return None


def default_handler(
    messages: list[ChatMessage],
    tools: list[dict[str, Any]] | None = None,
) -> LLMResponse:
    user_text = _last_user_text(messages)
    language = detect_language(user_text)
    haystack = "\n".join(message.content for message in messages).lower()
    tool_results = [message.content for message in messages if message.role == "tool"]
    asked_for_manager = any(
        token in user_text.lower()
        for token in ("manager", "менеджер", "оператор", "human", "человек")
    )
    if asked_for_manager and tools:
        already_created = any(
            "ticket" in item.lower() or "заявк" in item.lower() for item in tool_results
        )
        if not already_created:
            return LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="call-ticket",
                        name="create_ticket",
                        arguments={
                            "reason": "customer asked for a manager",
                            "summary": user_text,
                        },
                    )
                ]
            )
        return LLMResponse(content=_handoff_text(language))

    if "no-knowledge-hit" in user_text.lower():
        return LLMResponse(content=_refuse_text(language))

    if _looks_grounded(user_text, haystack):
        return LLMResponse(content=_grounded_text(language, haystack))

    if tools and not tool_results:
        return LLMResponse(
            tool_calls=[
                ToolCall(
                    id="call-search",
                    name="search_knowledge_base",
                    arguments={"query": user_text},
                )
            ]
        )
    return LLMResponse(content=_refuse_text(language))


def _last_user_text(messages: list[ChatMessage]) -> str:
    for message in reversed(messages):
        if message.role == "user":
            return _extract_question(message.content)
    return ""


def _extract_question(content: str) -> str:
    marker = "Customer question:\n"
    if marker not in content:
        return content
    rest = content.split(marker, 1)[1]
    return rest.split("\n\nKnowledge-base excerpts:", 1)[0].strip()


def _looks_grounded(question: str, haystack: str) -> bool:
    keywords = [
        "deliver",
        "достав",
        "return",
        "возврат",
        "payment",
        "оплат",
        "warranty",
        "гарант",
        "14",
        "courier",
        "курьер",
    ]
    question_l = question.lower()
    return any(word in question_l and word in haystack for word in keywords)


def _grounded_text(language: Language, haystack: str) -> str:
    if language == Language.RU:
        if "14" in haystack or "возврат" in haystack:
            return (
                "Товар можно вернуть в течение 14 дней, если сохранены упаковка и чек. "
                "Источник: политика возвратов."
            )
        return (
            "Доставка по городу занимает 1–2 рабочих дня, курьер связывается заранее. "
            "Источник: условия доставки."
        )
    if "14" in haystack or "return" in haystack:
        return (
            "You can return an item within 14 days if the packaging and receipt are intact. "
            "Source: returns policy."
        )
    return (
        "City delivery takes 1–2 business days, and the courier calls ahead. "
        "Source: delivery terms."
    )


def _refuse_text(language: Language) -> str:
    if language == Language.RU:
        return (
            "В документах компании нет ответа на этот вопрос. "
            "Могу передать обращение менеджеру."
        )
    return (
        "I could not find this in the company documents. "
        "I can hand the request to a human manager."
    )


def _handoff_text(language: Language) -> str:
    if language == Language.RU:
        return "Заявку создал. Менеджер свяжется с вами в рабочее время."
    return "I created a ticket. A manager will contact you during business hours."
