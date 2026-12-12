import asyncio

from uuid import uuid4
from unittest.mock import AsyncMock, Mock

from app.config import settings
from app.database import get_connection

from app.knowledge.embedder import Embedder
from app.knowledge.models import Identity

from app.memory.repository import MemoryRepository
from app.memory.service import MemoryService
from app.memory.models import MemoryNotFound

from app.conversations.repository import (
    ConversationRepository,
    ConversationNotFound,
    ConversationBusy,
    RequestConflict,
)

from app.conversations.service import ConversationService

from app.agent.models import AgentResult
from app.tools.models import ToolContext


def main():

    # Isolated test identities.
    suffix = uuid4().hex[:8]

    alice = Identity(
        user_id=f"alice-test-{suffix}",
        tenant_id=f"aurora-test-{suffix}",
        role="user",
    )

    anton = Identity(
        user_id=f"anton-test-{suffix}",
        tenant_id=alice.tenant_id,
        role="user",
    )

    olga = Identity(
        user_id=f"olga-test-{suffix}",
        tenant_id=alice.tenant_id,
        role="operator",
    )

    boris = Identity(
        user_id=f"boris-test-{suffix}",
        tenant_id=f"borealis-test-{suffix}",
        role="user",
    )

    embedder = Embedder(
        settings.embedding_model
    )

    memory = MemoryService(
        MemoryRepository(),
        embedder,
    )

    conversations = ConversationRepository()

    try:

        item = memory.remember(
            alice,
            "Я использую Linux для работы.",
        )

        assert item.version == 1

        print("PASS: remember")

        # New service instance, same database.
        restored_memory = MemoryService(
            MemoryRepository(),
            embedder,
        )

        results = restored_memory.search(
            alice,
            "Какая у меня операционная система?",
        )

        assert any(
            x.memory_id == item.memory_id
            and x.version == 1
            for x in results
        )

        print("PASS: persistent memory")

        for other in (anton, olga, boris):

            results = memory.search(
                other,
                "Linux",
            )

            assert not results

        print("PASS: memory owner isolation")

        updated = memory.update(
            alice,
            item.memory_id,
            "Теперь я использую Windows.",
        )

        assert updated.memory_id == item.memory_id
        assert updated.version == 2

        results = memory.search(
            alice,
            "Операционная система",
        )

        assert len(results) == 1
        assert results[0].version == 2
        assert "Windows" in results[0].text
        assert "Linux" not in results[0].text

        print("PASS: current version only")

        for other in (anton, olga, boris):

            try:
                memory.update(
                    other,
                    item.memory_id,
                    "Unauthorized update",
                )
            except MemoryNotFound:
                pass
            else:
                raise AssertionError(
                    "Foreign memory update allowed"
                )

            try:
                memory.delete(
                    other,
                    item.memory_id,
                )
            except MemoryNotFound:
                pass
            else:
                raise AssertionError(
                    "Foreign memory deletion allowed"
                )

        print("PASS: unauthorized update/delete blocked")

        first_conversation = conversations.create(alice)
        request_id = uuid4()

        conversations.start_request(
            alice,
            first_conversation,
            request_id,
            "Привет",
        )

        try:

            conversations.start_request(
                alice,
                first_conversation,
                uuid4(),
                "Concurrent request",
            )

        except ConversationBusy:
            pass

        else:
            raise AssertionError(
                "Concurrent request was accepted"
            )

        print("PASS: same conversation concurrency blocked")

        second_conversation = conversations.create(alice)
        second_request = uuid4()

        conversations.start_request(
            alice,
            second_conversation,
            second_request,
            "Другой диалог",
        )

        conversations.finish_request(
            alice,
            second_request,
            "cancelled",
        )

        assert conversations.history(
            alice,
            second_conversation,
        ) == []

        print("PASS: parallel conversations allowed")
        print("PASS: cancelled request excluded")

        conversations.finish_request(
            alice,
            request_id,
            "completed",
            {"answer": "Здравствуйте!"},
        )

        restored = ConversationRepository()

        history = restored.history(
            alice,
            first_conversation,
        )

        assert history == [
            {
                "role": "user",
                "content": "Привет",
            },
            {
                "role": "assistant",
                "content": "Здравствуйте!",
            },
        ]

        print("PASS: persistent conversation history")

        repeated = conversations.start_request(
            alice,
            first_conversation,
            request_id,
            "Привет",
        )

        assert repeated["status"] == "completed"
        assert repeated["result"]["answer"] == "Здравствуйте!"

        assert len(
            conversations.history(
                alice,
                first_conversation,
            )
        ) == 2

        print("PASS: request idempotency")

        try:

            conversations.start_request(
                alice,
                first_conversation,
                request_id,
                "Changed message",
            )

        except RequestConflict:
            pass

        else:
            raise AssertionError(
                "Request payload conflict was not detected"
            )

        print("PASS: request payload conflict detected")

        for other in (anton, olga, boris):

            try:

                conversations.history(
                    other,
                    first_conversation,
                )

            except ConversationNotFound:
                pass

            else:
                raise AssertionError(
                    "Foreign conversation accessible"
                )

        print("PASS: conversation isolation")

        # Verify integration with the agent without Groq.
        fake_agent = Mock()

        fake_agent.run = AsyncMock(
            return_value=AgentResult(
                answer="Вы используете Windows.",
                status="completed",
                latency_ms=1.0,
            )
        )

        service = ConversationService(
            restored,
            restored_memory,
            fake_agent,
        )

        context = ToolContext(
            identity=alice,
            access_token="fake-test-token",
        )

        result = asyncio.run(
            service.run(
                conversation_id=second_conversation,
                request_id=uuid4(),
                message="Какая у меня ОС?",
                context=context,
            )
        )

        assert result.status == "completed"

        call_args = fake_agent.run.call_args.kwargs

        assert call_args["history"] == []

        assert any(
            x.memory_id == item.memory_id
            and x.version == 2
            and "Windows" in x.text
            for x in call_args["memories"]
        )

        print("PASS: cross-conversation memory injection")

        memory.delete(
            alice,
            item.memory_id,
        )

        assert memory.search(
            alice,
            "Windows",
        ) == []

        print("PASS: deleted memory excluded")

        memory.rebuild_index()

        assert memory.search(
            alice,
            "Windows",
        ) == []

        print("PASS: deleted memory not restored by reindex")

        print("\nALL MEMORY TESTS PASSED")

    finally:

        # Remove only data belonging to this test run.
        with get_connection() as conn:
            with conn.cursor() as cur:

                cur.execute(
                    """
                    DELETE FROM agent.messages
                    WHERE conversation_id IN (
                        SELECT conversation_id
                        FROM agent.conversations
                        WHERE tenant_id = %s
                    )
                    """,
                    (alice.tenant_id,),
                )

                cur.execute(
                    """
                    DELETE FROM agent.requests
                    WHERE tenant_id = %s
                    """,
                    (alice.tenant_id,),
                )

                cur.execute(
                    """
                    DELETE FROM agent.conversations
                    WHERE tenant_id = %s
                    """,
                    (alice.tenant_id,),
                )

                cur.execute(
                    """
                    DELETE FROM agent.memory_versions
                    WHERE memory_id IN (
                        SELECT memory_id
                        FROM agent.memory_items
                        WHERE tenant_id = %s
                    )
                    """,
                    (alice.tenant_id,),
                )

                cur.execute(
                    """
                    DELETE FROM agent.memory_items
                    WHERE tenant_id = %s
                    """,
                    (alice.tenant_id,),
                )


if __name__ == "__main__":
    main()