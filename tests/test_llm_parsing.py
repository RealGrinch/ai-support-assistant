from support_assistant.llm.parsing import (
    merge_tool_calls,
    parse_json_tool_call,
    parse_openai_tool_calls,
)


def test_parse_openai_tool_calls() -> None:
    calls = parse_openai_tool_calls(
        {
            "tool_calls": [
                {
                    "id": "abc",
                    "function": {
                        "name": "search_knowledge_base",
                        "arguments": '{"query": "returns"}',
                    },
                }
            ]
        }
    )
    assert calls[0].name == "search_knowledge_base"
    assert calls[0].arguments["query"] == "returns"


def test_parse_json_fallback() -> None:
    call = parse_json_tool_call('{"tool": "create_ticket", "arguments": {"reason": "handoff"}}')
    assert call is not None
    assert call.name == "create_ticket"
    merged = merge_tool_calls("plain answer", [])
    assert merged.content == "plain answer"
    assert merged.tool_calls == []
