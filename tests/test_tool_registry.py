import asyncio
import json

from unittest.mock import AsyncMock, Mock

import pytest

from app.knowledge.models import Identity
from app.llm.models import ToolCall

from app.tools.models import ToolContext
from app.tools.registry import ToolRegistry

from tools_service.models import Account


@pytest.fixture
def context():
    return ToolContext(
        identity=Identity(
            user_id="alice",
            tenant_id="aurora",
            role="user",
        ),
        access_token="fake-test-token",
    )


@pytest.fixture
def registry():

    retriever = Mock()
    client = Mock()

    client.get_account = AsyncMock(
        return_value=Account(
            tenant_id="aurora",
            name="Aurora",
            plan="Team",
            region="eu",
            storage_used_gib=480,
            storage_limit_gib=500,
        )
    )

    return ToolRegistry(
        retriever=retriever,
        tools_client=client,
        top_k=5,
    )


def execute(
        registry,
        context,
        name,
        arguments,
):
    call = ToolCall(
        id="call-1",
        name=name,
        arguments=arguments,
    )

    return asyncio.run(
        registry.execute(call, context)
    )


def test_get_account(registry, context):

    result = execute(
        registry,
        context,
        "get_account",
        "{}",
    )

    assert result.success
    assert result.data["plan"] == "Team"

    registry.tools_client.get_account.assert_awaited_once_with(
        token="fake-test-token",
    )


def test_unknown_tool(registry, context):

    result = execute(
        registry,
        context,
        "execute_sql",
        "{}",
    )

    assert not result.success
    assert result.error_code == "UNKNOWN_TOOL"


def test_invalid_json(registry, context):

    result = execute(
        registry,
        context,
        "get_account",
        "{invalid-json",
    )

    assert not result.success
    assert result.error_code == "INVALID_ARGUMENTS"


def test_identity_override(registry, context):

    result = execute(
        registry,
        context,
        "get_account",
        '{"tenant_id":"borealis"}',
    )

    assert not result.success
    assert result.error_code == "INVALID_ARGUMENTS"

    registry.tools_client.get_account.assert_not_called()


def test_create_ticket_requires_confirmation(
        registry,
        context,
):

    result = execute(
        registry,
        context,
        "create_ticket",
        json.dumps({
            "service_id": "upload",
            "subject": "Slow upload",
            "description": "Test",
            "priority": "P2",
        }),
    )

    assert not result.success

    assert (
            result.error_code
            == "CONFIRMATION_REQUIRED"
    )


def test_context_does_not_serialize_token(context):

    serialized = context.model_dump_json()

    assert "fake-test-token" not in serialized
    assert "access_token" not in serialized


def test_foreign_account_is_rejected(
        registry,
        context,
):

    registry.tools_client.get_account.return_value = Account(
        tenant_id="borealis",
        name="Borealis",
        plan="Business",
        region="us",
        storage_used_gib=1200,
        storage_limit_gib=5000,
    )

    result = execute(
        registry,
        context,
        "get_account",
        "{}",
    )

    assert not result.success
    assert result.data is None


@pytest.mark.parametrize(
    "ticket_id",
    [
        "../account",
        "/account",
        "https://example.com",
        "T100?tenant=borealis",
    ],
)
def test_invalid_ticket_path(
        registry,
        context,
        ticket_id,
):

    result = execute(
        registry,
        context,
        "get_ticket",
        json.dumps({
            "ticket_id": ticket_id,
        }),
    )

    assert not result.success

    assert result.error_code == "INVALID_ARGUMENTS"


def test_search_uses_trusted_identity(
        registry,
        context,
):

    registry.retriever.search.return_value = []

    result = execute(
        registry,
        context,
        "search_knowledge",
        '{"query":"Как загрузить файл?"}',
    )

    assert result.success
    assert result.data["count"] == 0

    registry.retriever.search.assert_called_once_with(
        query="Как загрузить файл?",
        identity=context.identity,
        top_k=5,
    )