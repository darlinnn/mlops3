from typing import Literal

from pydantic import BaseModel, Field

from app.llm.models import TokenUsage
from app.tools.models import ToolResult


class AgentResult(BaseModel):
    answer: str

    status: Literal[
        "completed",
        "limit_reached",
        "error",
    ]

    llm_calls: int = 0
    llm_retries: int = 0
    tool_calls: int = 0

    tool_results: list[ToolResult] = Field(
        default_factory=list
    )

    usage: TokenUsage = Field(
        default_factory=TokenUsage
    )

    latency_ms: float

    error_code: str | None = None