"""YandexGPT adapter for the Foundation Models completion API."""

from __future__ import annotations

from typing import Any

import httpx

from support_assistant.exceptions import ConfigurationError, ProviderError
from support_assistant.llm.parsing import merge_tool_calls
from support_assistant.models import ChatMessage, LLMResponse

_JSON_TOOL_INSTRUCTION = (
    "If you need a tool, reply with a single JSON object and nothing else: "
    '{"tool": "<name>", "arguments": { ... }}. '
    "Otherwise reply with the final customer-facing answer only."
)


class YandexGPTProvider:
    def __init__(
        self,
        api_key: str,
        folder_id: str,
        model: str = "yandexgpt-lite",
        base_url: str = "https://llm.api.cloud.yandex.net",
        temperature: float = 0.2,
        max_tokens: int = 800,
        timeout: float = 60.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        if not api_key or not folder_id:
            raise ConfigurationError("YANDEX_API_KEY and YANDEX_FOLDER_ID are required")
        self._api_key = api_key
        self._folder_id = folder_id
        self._model = model
        self._base_url = base_url.rstrip("/")
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(timeout=timeout)

    async def complete(
        self,
        messages: list[ChatMessage],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        yandex_messages = [_to_yandex_message(message) for message in messages]
        if tools:
            names = ", ".join(tool["name"] for tool in tools)
            yandex_messages.insert(
                0,
                {
                    "role": "system",
                    "text": f"{_JSON_TOOL_INSTRUCTION} Available tools: {names}.",
                },
            )
        payload = {
            "modelUri": _model_uri(self._folder_id, self._model),
            "completionOptions": {
                "stream": False,
                "temperature": self._temperature,
                "maxTokens": str(self._max_tokens),
            },
            "messages": yandex_messages,
        }
        try:
            response = await self._client.post(
                f"{self._base_url}/foundationModels/v1/completion",
                json=payload,
                headers={
                    "Authorization": f"Api-Key {self._api_key}",
                    "Content-Type": "application/json",
                    "x-folder-id": self._folder_id,
                },
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ProviderError(f"YandexGPT request failed: {exc}") from exc
        data = response.json()
        alternatives = ((data.get("result") or {}).get("alternatives")) or [{}]
        message = alternatives[0].get("message") or {}
        content = str(message.get("text") or "")
        merged = merge_tool_calls(content, [])
        merged.raw = data
        return merged

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()


def _model_uri(folder_id: str, model: str) -> str:
    if model.startswith("gpt://"):
        return model
    if "/" in model:
        return f"gpt://{folder_id}/{model}"
    return f"gpt://{folder_id}/{model}/latest"


def _to_yandex_message(message: ChatMessage) -> dict[str, str]:
    role = "user" if message.role == "tool" else message.role
    text = message.content
    if message.role == "tool":
        text = f"Tool {message.name or 'tool'} result:\n{message.content}"
    return {"role": role, "text": text}
