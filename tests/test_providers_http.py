"""HTTP adapters with a fake transport. No live network calls."""

from __future__ import annotations

import json

import httpx

from support_assistant.llm.gigachat import GigaChatProvider
from support_assistant.llm.openai_compat import OpenAICompatProvider
from support_assistant.llm.yandexgpt import YandexGPTProvider
from support_assistant.models import ChatMessage


def _client(handler: httpx.MockTransport) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=handler)


async def test_openai_compat_parses_tool_call() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/chat/completions")
        payload = {
            "choices": [
                {
                    "message": {
                        "content": "",
                        "tool_calls": [
                            {
                                "id": "call_1",
                                "function": {
                                    "name": "search_knowledge_base",
                                    "arguments": '{"query": "delivery"}',
                                },
                            }
                        ],
                    }
                }
            ]
        }
        return httpx.Response(200, json=payload)

    provider = OpenAICompatProvider(
        base_url="http://llm.local/v1",
        api_key="test",
        model="demo",
        client=_client(httpx.MockTransport(handler)),
    )
    result = await provider.complete(
        [ChatMessage(role="user", content="delivery?")],
        tools=[{"name": "search_knowledge_base"}],
    )
    assert result.tool_calls[0].name == "search_knowledge_base"
    await provider.aclose()


async def test_gigachat_oauth_and_function_call() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/oauth"):
            return httpx.Response(200, json={"access_token": "tok", "expires_at": 9_999_999_999})
        body = json.loads(request.content.decode())
        assert body["function_call"] == "auto"
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": "",
                            "function_call": {
                                "name": "create_ticket",
                                "arguments": {"reason": "handoff"},
                            },
                        }
                    }
                ]
            },
        )

    provider = GigaChatProvider(
        credentials="abc",
        auth_url="http://gigachat.local/oauth",
        base_url="http://gigachat.local",
        client=_client(httpx.MockTransport(handler)),
    )
    result = await provider.complete(
        [ChatMessage(role="user", content="manager please")],
        tools=[{"name": "create_ticket", "parameters": {}}],
    )
    assert result.tool_calls[0].name == "create_ticket"
    await provider.aclose()


async def test_yandexgpt_reads_text_and_json_tool() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert "foundationModels/v1/completion" in str(request.url)
        return httpx.Response(
            200,
            json={
                "result": {
                    "alternatives": [
                        {
                            "message": {
                                "text": (
                                    '{"tool": "search_knowledge_base", '
                                    '"arguments": {"query": "оплата"}}'
                                )
                            }
                        }
                    ]
                }
            },
        )

    provider = YandexGPTProvider(
        api_key="key",
        folder_id="folder",
        base_url="http://yandex.local",
        client=_client(httpx.MockTransport(handler)),
    )
    result = await provider.complete(
        [ChatMessage(role="user", content="Как оплатить?")],
        tools=[{"name": "search_knowledge_base"}],
    )
    assert result.tool_calls[0].arguments["query"] == "оплата"
    await provider.aclose()
