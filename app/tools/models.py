from typing import Any

from pydantic import BaseModel, Field

from app.knowledge.models import Identity


class ToolContext(BaseModel):
    identity: Identity

    access_token: str = Field(
        exclude=True,
        repr=False,
    )


class ToolResult(BaseModel):
    tool_call_id: str
    tool_name: str

    success: bool

    data: dict[str, Any] | None = None

    error_code: str | None = None
    error_message: str | None = None

    latency_ms: float