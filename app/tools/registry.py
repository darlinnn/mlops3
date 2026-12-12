import asyncio
import json
import time
from typing import Any

import httpx
from pydantic import ValidationError

from app.config import settings
from app.knowledge.access import can_access_document
from app.knowledge.retriever import PostgresRetriever
from app.llm.models import ToolCall
from app.tools.client import ToolsClient

from app.tools.models import (
    ToolContext,
    ToolResult,
)

from app.tools.schemas import (
    TOOL_MODELS,
    get_tool_definitions,
)


class ToolRegistry:

    def __init__(
            self,
            retriever: PostgresRetriever,
            tools_client: ToolsClient,
            top_k: int | None = None,
    ):
        self.retriever = retriever
        self.tools_client = tools_client

        self.top_k = (
            top_k
            if top_k is not None
            else settings.retrieval_top_k
        )

        if self.top_k <= 0:
            raise ValueError("top_k must be positive")

    def definitions(self) -> list[dict]:
        return get_tool_definitions()

    async def execute(
            self,
            call: ToolCall,
            context: ToolContext,
    ) -> ToolResult:

        started = time.perf_counter()

        def result(
                success: bool,
                data: dict | None = None,
                error_code: str | None = None,
                error_message: str | None = None,
        ) -> ToolResult:

            return ToolResult(
                tool_call_id=call.id,
                tool_name=call.name,
                success=success,
                data=data,
                error_code=error_code,
                error_message=error_message,
                latency_ms=(
                                   time.perf_counter() - started
                           ) * 1000,
            )

        # 1. Validate tool name
        model = TOOL_MODELS.get(call.name)

        if model is None:
            return result(
                success=False,
                error_code="UNKNOWN_TOOL",
                error_message="Unknown tool",
            )

        # 2. Validate tool arguments
        try:
            raw_arguments = json.loads(
                call.arguments
            )

            arguments = model.model_validate(
                raw_arguments
            )

        except (
                json.JSONDecodeError,
                ValidationError,
        ):
            return result(
                success=False,
                error_code="INVALID_ARGUMENTS",
                error_message="Invalid tool arguments",
            )

        # 3. Block write operations for now
        if call.name == "create_ticket":
            return result(
                success=False,
                error_code="CONFIRMATION_REQUIRED",
                error_message=(
                    "Ticket creation requires "
                    "user confirmation"
                ),
            )

        # 4. Execute read-only tool
        try:
            data = await self._execute_tool(
                name=call.name,
                arguments=arguments.model_dump(),
                context=context,
            )

            return result(
                success=True,
                data=data,
            )

        except httpx.TimeoutException:
            return result(
                success=False,
                error_code="TOOL_TIMEOUT",
                error_message="Business API timeout",
            )

        except httpx.HTTPStatusError as exc:

            status = exc.response.status_code

            if status in (401, 403):
                code = "ACCESS_DENIED"

            elif status == 404:
                code = "NOT_FOUND"

            elif status == 429:
                code = "RATE_LIMIT"

            else:
                code = "TOOL_HTTP_ERROR"

            return result(
                success=False,
                error_code=code,
                error_message=f"Business API HTTP {status}",
            )

        except httpx.RequestError:
            return result(
                success=False,
                error_code="TOOL_UNAVAILABLE",
                error_message="Business API unavailable",
            )

        except (ValidationError, json.JSONDecodeError):
            return result(
                success=False,
                error_code="INVALID_TOOL_RESPONSE",
                error_message="Invalid tool response",
            )

        except Exception:
            return result(
                success=False,
                error_code="TOOL_EXECUTION_ERROR",
                error_message="Tool execution failed",
            )

    async def _execute_tool(
            self,
            name: str,
            arguments: dict[str, Any],
            context: ToolContext,
    ) -> dict[str, Any]:

        if name == "search_knowledge":

            results = await asyncio.to_thread(
                self.retriever.search,
                query=arguments["query"],
                identity=context.identity,
                top_k=self.top_k,
            )

            chunks = [
                {
                    **item.chunk.model_dump(),
                    "score": item.score,
                }
                for item in results
                if can_access_document(
                    item.chunk,
                    context.identity,
                )
            ]

            return {
                "query": arguments["query"],
                "top_k": self.top_k,
                "count": len(chunks),
                "chunks": chunks,
            }

        if name == "get_account":

            account = await self.tools_client.get_account(
                token=context.access_token,
            )

            if account.tenant_id != context.identity.tenant_id:
                raise ValueError("Tenant mismatch")

            data = account.model_dump()

            data["storage_free_gib"] = max(
                0.0,
                account.storage_limit_gib
                - account.storage_used_gib,
                )

            data["storage_used_percent"] = round(
                account.storage_used_gib
                / account.storage_limit_gib
                * 100,
                2,
                )

            return data

        if name == "get_service_status":

            service = (
                await self.tools_client.get_service_status(
                    token=context.access_token,
                    service_id=arguments["service_id"],
                )
            )

            if service.service_id != arguments["service_id"]:
                raise ValueError("Service mismatch")

            return service.model_dump()

        if name == "get_ticket":

            ticket = await self.tools_client.get_ticket(
                token=context.access_token,
                ticket_id=arguments["ticket_id"],
            )

            if ticket.ticket_id != arguments["ticket_id"]:
                raise ValueError("Ticket mismatch")

            if ticket.tenant_id != context.identity.tenant_id:
                raise ValueError("Tenant mismatch")

            if (
                    context.identity.role != "operator"
                    and ticket.user_id != context.identity.user_id
            ):
                raise ValueError("Ticket owner mismatch")

            return ticket.model_dump()

        raise ValueError("Unsupported tool")