"""LLM provider protocol and shared tool schema."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from support_assistant.models import ChatMessage, LLMResponse

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "search_knowledge_base",
        "description": (
            "Search the company knowledge base for passages that answer a customer question."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query in the customer's language.",
                }
            },
            "required": ["query"],
        },
    },
    {
        "name": "create_ticket",
        "description": (
            "Create a handoff ticket so a human manager can follow up with the customer."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "reason": {
                    "type": "string",
                    "description": "Why a human is needed.",
                },
                "summary": {
                    "type": "string",
                    "description": "Short summary of the customer's request.",
                },
            },
            "required": ["reason"],
        },
    },
]


@runtime_checkable
class LLMProvider(Protocol):
    async def complete(
        self,
        messages: list[ChatMessage],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse: ...

    async def aclose(self) -> None: ...
