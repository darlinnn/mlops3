from pydantic import BaseModel, Field


class ToolCall(BaseModel):
    id: str
    name: str
    arguments: str


class TokenUsage(BaseModel):
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None


class LLMResponse(BaseModel):
    model: str
    content: str | None = None

    tool_calls: list[ToolCall] = Field(
        default_factory=list
    )

    usage: TokenUsage = Field(
        default_factory=TokenUsage
    )

    latency_ms: float
    finish_reason: str | None = None