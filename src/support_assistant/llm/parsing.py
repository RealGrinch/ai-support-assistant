"""Parse tool calls from native payloads or a JSON fallback."""

from __future__ import annotations

import json
import re
import uuid
from typing import Any

from support_assistant.models import LLMResponse, ToolCall

_JSON_OBJECT = re.compile(r"\{.*\}", re.DOTALL)


def parse_openai_tool_calls(payload: dict[str, Any]) -> list[ToolCall]:
    calls: list[ToolCall] = []
    for item in payload.get("tool_calls") or []:
        function = item.get("function") or {}
        calls.append(
            ToolCall(
                id=str(item.get("id") or uuid.uuid4()),
                name=str(function.get("name") or item.get("name") or ""),
                arguments=_coerce_arguments(function.get("arguments") or item.get("arguments")),
            )
        )
    function_call = payload.get("function_call")
    if function_call and not calls:
        calls.append(
            ToolCall(
                id=str(uuid.uuid4()),
                name=str(function_call.get("name") or ""),
                arguments=_coerce_arguments(function_call.get("arguments")),
            )
        )
    return [call for call in calls if call.name]


def parse_json_tool_call(content: str) -> ToolCall | None:
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?", "", text).removesuffix("```").strip()
    match = _JSON_OBJECT.search(text)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    name = data.get("tool") or data.get("name")
    if not name:
        return None
    arguments = data.get("arguments") or data.get("args") or {}
    if not isinstance(arguments, dict):
        arguments = {}
    return ToolCall(id=str(uuid.uuid4()), name=str(name), arguments=arguments)


def merge_tool_calls(content: str, native: list[ToolCall]) -> LLMResponse:
    if native:
        return LLMResponse(content=content, tool_calls=native)
    parsed = parse_json_tool_call(content)
    if parsed:
        return LLMResponse(content="", tool_calls=[parsed])
    return LLMResponse(content=content)


def _coerce_arguments(value: object) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if isinstance(value, str) and value.strip():
        try:
            loaded = json.loads(value)
        except json.JSONDecodeError:
            return {"raw": value}
        if isinstance(loaded, dict):
            return loaded
    return {}
