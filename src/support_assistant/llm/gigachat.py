"""GigaChat adapter: OAuth token + chat completions with function calling."""

from __future__ import annotations

import time
import uuid
from typing import Any

import httpx

from support_assistant.exceptions import ConfigurationError, ProviderError
from support_assistant.llm.parsing import merge_tool_calls, parse_openai_tool_calls
from support_assistant.models import ChatMessage, LLMResponse


class GigaChatProvider:
    def __init__(
        self,
        credentials: str,
        scope: str = "GIGACHAT_API_PERS",
        model: str = "GigaChat",
        auth_url: str = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth",
        base_url: str = "https://api.giga.chat",
        verify_ssl: bool = True,
        temperature: float = 0.2,
        max_tokens: int = 800,
        timeout: float = 60.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        if not credentials:
            raise ConfigurationError("GIGACHAT_CREDENTIALS is required for the GigaChat provider")
        self._credentials = credentials
        self._scope = scope
        self._model = model
        self._auth_url = auth_url
        self._base_url = base_url.rstrip("/")
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(timeout=timeout, verify=verify_ssl)
        self._token: str | None = None
        self._token_expires_at = 0.0

    async def complete(
        self,
        messages: list[ChatMessage],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        token = await self._ensure_token()
        payload: dict[str, Any] = {
            "model": self._model,
            "temperature": self._temperature,
            "max_tokens": self._max_tokens,
            "messages": [_to_gigachat_message(message) for message in messages],
        }
        if tools:
            payload["functions"] = tools
            payload["function_call"] = "auto"
        try:
            response = await self._client.post(
                f"{self._base_url}/v1/chat/completions",
                json=payload,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ProviderError(f"GigaChat request failed: {exc}") from exc
        data = response.json()
        choice = (data.get("choices") or [{}])[0]
        message = choice.get("message") or {}
        content = str(message.get("content") or "")
        native = parse_openai_tool_calls(message)
        merged = merge_tool_calls(content, native)
        merged.raw = data
        return merged

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def _ensure_token(self) -> str:
        if self._token and time.time() < self._token_expires_at - 30:
            return self._token
        try:
            response = await self._client.post(
                self._auth_url,
                data={"scope": self._scope},
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "application/json",
                    "RqUID": str(uuid.uuid4()),
                    "Authorization": f"Basic {self._credentials}",
                },
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ProviderError(f"GigaChat OAuth failed: {exc}") from exc
        data = response.json()
        token = data.get("access_token")
        if not token:
            raise ProviderError("GigaChat OAuth response did not include access_token")
        expires_at = data.get("expires_at")
        self._token = str(token)
        if isinstance(expires_at, (int, float)) and expires_at > 10_000_000_000:
            self._token_expires_at = float(expires_at) / 1000.0
        elif isinstance(expires_at, (int, float)):
            self._token_expires_at = float(expires_at)
        else:
            self._token_expires_at = time.time() + 25 * 60
        return self._token


def _to_gigachat_message(message: ChatMessage) -> dict[str, Any]:
    if message.role == "tool":
        return {
            "role": "function",
            "name": message.name or "tool",
            "content": message.content,
        }
    return {"role": message.role, "content": message.content}
