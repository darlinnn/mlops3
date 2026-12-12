import asyncio
import logging

from uuid import UUID

from app.agent.loop import Agent
from app.agent.models import AgentResult
from app.tools.models import ToolContext

from app.memory.service import MemoryService

from app.conversations.repository import (
    ConversationRepository,
    RequestConflict,
)


logger = logging.getLogger(__name__)


class ConversationService:

    def __init__(
            self,
            repository: ConversationRepository,
            memory: MemoryService,
            agent: Agent,
    ):

        self.repository = repository
        self.memory = memory
        self.agent = agent

    async def run(
            self,
            conversation_id: UUID,
            request_id: UUID,
            message: str,
            context: ToolContext,
    ) -> AgentResult:

        existing = await asyncio.to_thread(
            self.repository.start_request,
            identity=context.identity,
            conversation_id=conversation_id,
            request_id=request_id,
            message=message,
        )

        if existing is not None:

            if existing["result"] is not None:
                return AgentResult.model_validate(
                    existing["result"]
                )

            raise RequestConflict()

        try:

            history = await asyncio.to_thread(
                self.repository.history,
                identity=context.identity,
                conversation_id=conversation_id,
            )

            memories = await asyncio.to_thread(
                self.memory.search,
                identity=context.identity,
                query=message,
            )

            result = await self.agent.run(
                user_message=message,
                context=context,
                history=history,
                memories=memories,
            )

        except asyncio.CancelledError:

            await asyncio.to_thread(
                self.repository.finish_request,
                identity=context.identity,
                request_id=request_id,
                status="cancelled",
            )

            raise

        except Exception as exc:

            logger.error(
                "Conversation failed: %s",
                type(exc).__name__,
            )

            result = AgentResult(
                answer="Не удалось обработать запрос.",
                status="error",
                latency_ms=0,
                error_code="CONVERSATION_ERROR",
            )

        request_status = (
            "completed"
            if result.status == "completed"
            else "error"
        )

        await asyncio.to_thread(
            self.repository.finish_request,
            identity=context.identity,
            request_id=request_id,
            status=request_status,
            result=result.model_dump(mode="json"),
        )

        return result