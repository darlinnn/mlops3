import asyncio

from unittest.mock import AsyncMock, Mock

from app.agent.loop import Agent
from app.knowledge.models import Identity
from app.llm.models import (
    LLMResponse,
    TokenUsage,
    ToolCall,
)

from app.tools.models import (
    ToolContext,
    ToolResult,
)


def make_context():
    return ToolContext(
        identity=Identity(
            user_id="alice",
            tenant_id="aurora",
            role="user",
        ),
        access_token="fake-token",
    )


def make_agent(responses):

    llm = Mock()

    llm.complete = AsyncMock(
        side_effect=responses
    )

    registry = Mock()

    registry.definitions.return_value = []

    registry.execute = AsyncMock(
        return_value=ToolResult(
            tool_call_id="call-1",
            tool_name="get_account",
            success=True,
            data={"plan": "Team"},
            latency_ms=10,
        )
    )

    return Agent(llm, registry)


def final_response():
    return LLMResponse(
        model="fake-model",
        content="Ваш тариф Team.",
        usage=TokenUsage(
            input_tokens=100,
            output_tokens=20,
            total_tokens=120,
        ),
        latency_ms=10,
        finish_reason="stop",
    )


def tool_response():
    return LLMResponse(
        model="fake-model",
        tool_calls=[
            ToolCall(
                id="call-1",
                name="get_account",
                arguments="{}",
            )
        ],
        usage=TokenUsage(
            input_tokens=50,
            output_tokens=10,
            total_tokens=60,
        ),
        latency_ms=10,
        finish_reason="tool_calls",
    )


def test_answer_without_tools():

    agent = make_agent([
        final_response(),
    ])

    result = asyncio.run(
        agent.run("Привет", make_context())
    )

    assert result.status == "completed"
    assert result.llm_calls == 1
    assert result.tool_calls == 0

    agent.registry.execute.assert_not_called()


def test_answer_with_tool():

    agent = make_agent([
        tool_response(),
        final_response(),
    ])

    result = asyncio.run(
        agent.run(
            "Какой у меня тариф?",
            make_context(),
        )
    )

    assert result.status == "completed"
    assert result.answer == "Ваш тариф Team."
    assert result.llm_calls == 2
    assert result.tool_calls == 1
    assert result.usage.total_tokens == 180
    assert len(result.tool_results) == 1


def test_repeated_tool_limit(monkeypatch):

    monkeypatch.setattr(
        "app.agent.loop.settings.agent_max_repeated_calls",
        2,
    )

    monkeypatch.setattr(
        "app.agent.loop.settings.agent_max_steps",
        6,
    )

    monkeypatch.setattr(
        "app.agent.loop.settings.agent_max_tool_calls",
        10,
    )

    agent = make_agent([
        tool_response(),
        tool_response(),
        tool_response(),
    ])

    result = asyncio.run(
        agent.run("Какой тариф?", make_context())
    )

    assert result.status == "limit_reached"
    assert result.error_code == "REPEATED_TOOL_CALL"
    assert result.tool_calls == 2


def test_tool_call_budget(monkeypatch):

    monkeypatch.setattr(
        "app.agent.loop.settings.agent_max_tool_calls",
        1,
    )

    agent = make_agent([
        tool_response(),
        tool_response(),
    ])

    result = asyncio.run(
        agent.run("Какой тариф?", make_context())
    )

    assert result.status == "limit_reached"
    assert result.error_code == "TOOL_CALL_LIMIT"
    assert result.tool_calls == 1


def test_max_steps(monkeypatch):

    monkeypatch.setattr(
        "app.agent.loop.settings.agent_max_steps",
        1,
    )

    agent = make_agent([
        tool_response(),
    ])

    result = asyncio.run(
        agent.run("Какой тариф?", make_context())
    )

    assert result.status == "limit_reached"
    assert result.error_code == "MAX_STEPS"


def test_llm_failure():

    agent = make_agent([
        RuntimeError("Provider unavailable"),
    ])

    result = asyncio.run(
        agent.run("Привет", make_context())
    )

    assert result.status == "error"
    assert result.error_code == "AGENT_ERROR"


def test_agent_timeout(monkeypatch):

    monkeypatch.setattr(
        "app.agent.loop.settings.agent_timeout_sec",
        0.01,
    )

    agent = make_agent([])

    async def slow_response(**kwargs):
        await asyncio.sleep(1)

    agent.llm.complete = AsyncMock(
        side_effect=slow_response
    )

    result = asyncio.run(
        agent.run("Привет", make_context())
    )

    assert result.status == "limit_reached"
    assert result.error_code == "TIMEOUT"