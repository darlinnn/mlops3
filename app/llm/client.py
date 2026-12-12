import asyncio
import time
from typing import Any

from openai import AsyncOpenAI

from app.config import settings
from app.llm.models import (
    LLMResponse,
    TokenUsage,
    ToolCall,
)


class LLMClient:

    def __init__(self):
        if not settings.llm_api_key:
            raise RuntimeError(
                "LLM_API_KEY is not configured"
            )

        self.model = settings.llm_model

        self.client = AsyncOpenAI(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            timeout=settings.llm_timeout_sec,
            max_retries=0,
        )

    async def complete(
            self,
            messages: list[dict[str, Any]],
            tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:

        started = time.perf_counter()

        params = {
            "model": self.model,
            "messages": messages,
            "max_completion_tokens": (
                settings.llm_max_output_tokens
            ),
        }

        if tools:
            params["tools"] = tools
            params["tool_choice"] = "auto"

        async with asyncio.timeout(
                settings.llm_timeout_sec
        ):
            response = await (
                self.client.chat.completions.create(
                    **params
                )
            )

        latency_ms = (
                             time.perf_counter() - started
                     ) * 1000

        choice = response.choices[0]
        message = choice.message

        tool_calls = [
            ToolCall(
                id=call.id,
                name=call.function.name,
                arguments=call.function.arguments,
            )
            for call in message.tool_calls or []
            if call.type == "function"
        ]

        usage = TokenUsage()

        if response.usage is not None:
            usage = TokenUsage(
                input_tokens=(
                    response.usage.prompt_tokens
                ),
                output_tokens=(
                    response.usage.completion_tokens
                ),
                total_tokens=(
                    response.usage.total_tokens
                ),
            )

        return LLMResponse(
            model=response.model,
            content=message.content,
            tool_calls=tool_calls,
            usage=usage,
            latency_ms=latency_ms,
            finish_reason=choice.finish_reason,
        )

    async def close(self):
        await self.client.close()