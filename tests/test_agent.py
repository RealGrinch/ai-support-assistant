from support_assistant.container import AppContainer
from support_assistant.llm.fake import FakeLLM
from support_assistant.models import LLMResponse, ToolCall


async def test_agent_answers_delivery_question(container: AppContainer) -> None:
    answer = await container.agent.ask(
        "How long does city delivery take?",
        session_id="s1",
        channel="test",
    )
    assert answer.refused is False
    assert "1" in answer.text or "delivery" in answer.text.lower()
    assert answer.citations
    assert answer.language.value == "en"


async def test_agent_answers_in_russian(container: AppContainer) -> None:
    answer = await container.agent.ask(
        "Сколько дней есть на возврат товара?",
        session_id="s2",
        channel="test",
    )
    assert answer.language.value == "ru"
    assert "14" in answer.text
    assert "Источник" in answer.text or "источник" in answer.text.lower() or answer.citations


async def test_agent_refuses_unknown_question(container: AppContainer) -> None:
    answer = await container.agent.ask(
        "Do you sell quantum banana spaceships?",
        session_id="s3",
        channel="test",
    )
    assert answer.refused is True
    assert answer.offer_handoff is True
    assert answer.citations == []


async def test_agent_creates_ticket_when_customer_asks_for_manager(
    container: AppContainer,
) -> None:
    container.llm = FakeLLM()  # type: ignore[misc]
    answer = await container.agent.ask(
        "Please connect me to a manager about delivery",
        session_id="s4",
        channel="test",
    )
    tickets = await container.storage.list_tickets()
    assert tickets
    assert answer.ticket_id == tickets[0].id
    assert "ticket" in answer.text.lower() or "manager" in answer.text.lower()


async def test_scripted_tool_loop_search(container: AppContainer) -> None:
    scripted = FakeLLM(
        scripted=[
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="1",
                        name="search_knowledge_base",
                        arguments={"query": "warranty lamps"},
                    )
                ]
            ),
            LLMResponse(content="Lamps have a 12-month warranty. [en/warranty.md, p.1]"),
        ]
    )
    container.agent._llm = scripted
    answer = await container.agent.ask(
        "What warranty do lamps have?",
        session_id="s5",
        channel="test",
    )
    assert "12-month" in answer.text
    assert scripted.calls
    assert any(message.role == "tool" for message in scripted.calls[-1])
