import pytest

from pydantic import ValidationError

from app.tools.schemas import (
    TOOL_MODELS,
    get_tool_definitions,
)


def test_all_tools_are_registered():
    definitions = get_tool_definitions()

    names = {
        tool["function"]["name"]
        for tool in definitions
    }

    assert names == {
        "search_knowledge",
        "get_account",
        "get_service_status",
        "get_ticket",
        "create_ticket",
    }

    assert len(definitions) == 5


@pytest.mark.parametrize(
    "tool_name,arguments",
    [
        ("search_knowledge", {"query": "Как загрузить файл?"}),
        ("get_account", {}),
        ("get_service_status", {"service_id": "upload"}),
        ("get_ticket", {"ticket_id": "T100"}),
        (
                "create_ticket",
                {
                    "service_id": "upload",
                    "subject": "Slow upload",
                    "description": "Upload is too slow",
                    "priority": "P2",
                },
        ),
    ],
)
def test_valid_arguments(tool_name, arguments):
    model = TOOL_MODELS[tool_name]

    result = model.model_validate(arguments)

    assert result is not None


@pytest.mark.parametrize(
    "tool_name,arguments",
    [
        ("search_knowledge", {}),
        ("search_knowledge", {"query": ""}),
        ("search_knowledge", {"query": "test", "top_k": 100}),
        ("get_account", {"tenant_id": "borealis"}),
        ("get_account", {"user_id": "boris"}),
        ("get_account", {"role": "operator"}),
        ("get_service_status", {}),
        ("get_ticket", {}),
        ("get_ticket", {"ticket_id": 100}),
        (
                "get_ticket",
                {
                    "ticket_id": "T200",
                    "tenant_id": "borealis",
                },
        ),
        (
                "create_ticket",
                {
                    "service_id": "upload",
                    "subject": "Test",
                    "description": "Test",
                    "priority": "P9",
                },
        ),
        (
                "create_ticket",
                {
                    "service_id": "upload",
                    "subject": "Test",
                    "description": "Test",
                    "priority": "P2",
                    "user_id": "boris",
                },
        ),
    ],
)
def test_invalid_arguments(tool_name, arguments):
    model = TOOL_MODELS[tool_name]

    with pytest.raises(ValidationError):
        model.model_validate(arguments)


@pytest.mark.parametrize(
    "field",
    [
        "user_id",
        "tenant_id",
        "role",
        "token",
        "idempotency_key",
    ],
)
def test_no_trusted_fields_in_tool_schemas(field):
    definitions = get_tool_definitions()

    for tool in definitions:
        properties = (
            tool["function"]["parameters"]
            .get("properties", {})
        )

        assert field not in properties