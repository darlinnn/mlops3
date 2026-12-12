from pydantic import BaseModel, ConfigDict, Field

from tools_service.models import CreateTicketRequest


class ToolArguments(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True,
    )


class SearchKnowledgeArgs(ToolArguments):
    query: str = Field(
        min_length=1,
        max_length=2000,
    )


class GetAccountArgs(ToolArguments):
    pass


class GetServiceStatusArgs(ToolArguments):
    service_id: str = Field(
        min_length=1,
        max_length=100,
        pattern=r"^[a-zA-Z0-9_-]+$",
    )


class GetTicketArgs(ToolArguments):
    ticket_id: str = Field(
        min_length=1,
        max_length=100,
        pattern=r"^[a-zA-Z0-9_-]+$",
    )


TOOL_MODELS: dict[str, type[BaseModel]] = {
    "search_knowledge": SearchKnowledgeArgs,
    "get_account": GetAccountArgs,
    "get_service_status": GetServiceStatusArgs,
    "get_ticket": GetTicketArgs,
    "create_ticket": CreateTicketRequest,
}


TOOL_DESCRIPTIONS = {
    "search_knowledge": (
        "Поиск по документации NimbusDesk. "
        "Используй для вопросов о функциях, "
        "правилах, настройках и инструкциях."
    ),

    "get_account": (
        "Получить актуальный тариф, регион "
        "и квоту хранилища организации пользователя."
    ),

    "get_service_status": (
        "Получить актуальное состояние сервиса "
        "в регионе организации пользователя. "
        "Известные сервисы: upload, auth, search."
    ),

    "get_ticket": (
        "Получить информацию о существующем "
        "обращении в поддержку по его идентификатору."
    ),

    "create_ticket": (
        "Подготовить предложение о создании "
        "обращения в поддержку. "
        "Обращение не будет создано до явного "
        "подтверждения пользователем. "
        "Приоритеты: P1 — критический, "
        "P2 — высокий, P3 — обычный."
    ),
}


def get_tool_definitions() -> list[dict]:
    return [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": TOOL_DESCRIPTIONS[name],
                "parameters": model.model_json_schema(),
            },
        }
        for name, model in TOOL_MODELS.items()
    ]