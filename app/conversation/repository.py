from uuid import UUID, uuid4

from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.database import get_connection
from app.config import settings
from app.knowledge.models import Identity


class ConversationNotFound(Exception):
    pass


class ConversationBusy(Exception):
    pass


class RequestConflict(Exception):
    pass


class ConversationRepository:

    def create(self, identity: Identity) -> UUID:

        conversation_id = uuid4()

        with get_connection() as conn:
            with conn.cursor() as cur:

                cur.execute(
                    """
                    INSERT INTO agent.conversations (
                        conversation_id,
                        tenant_id,
                        user_id
                    )
                    VALUES (%s, %s, %s)
                    """,
                    (
                        conversation_id,
                        identity.tenant_id,
                        identity.user_id,
                    ),
                )

        return conversation_id

    def start_request(
            self,
            identity: Identity,
            conversation_id: UUID,
            request_id: UUID,
            message: str,
    ):

        try:
            with get_connection() as conn:
                with conn.cursor(
                        row_factory=dict_row
                ) as cur:

                    cur.execute(
                        """
                        SELECT conversation_id
                        FROM agent.conversations
                        WHERE conversation_id = %s
                          AND tenant_id = %s
                          AND user_id = %s
                            FOR UPDATE
                        """,
                        (
                            conversation_id,
                            identity.tenant_id,
                            identity.user_id,
                        ),
                    )

                    if cur.fetchone() is None:
                        raise ConversationNotFound()

                    cur.execute(
                        """
                        SELECT *
                        FROM agent.requests
                        WHERE request_id = %s
                        """,
                        (request_id,),
                    )

                    existing = cur.fetchone()

                    if existing is not None:

                        if (
                                existing["tenant_id"]
                                != identity.tenant_id

                                or existing["user_id"]
                                != identity.user_id

                                or existing["conversation_id"]
                                != conversation_id

                                or existing["user_message"]
                                != message
                        ):
                            raise RequestConflict()

                        if existing["status"] == "running":
                            raise ConversationBusy()

                        return existing

                    cur.execute(
                        """
                        INSERT INTO agent.requests (
                            request_id,
                            conversation_id,
                            tenant_id,
                            user_id,
                            user_message,
                            status
                        )
                        VALUES (
                                   %s, %s, %s, %s, %s,
                                   'running'
                               )
                        """,
                        (
                            request_id,
                            conversation_id,
                            identity.tenant_id,
                            identity.user_id,
                            message,
                        ),
                    )

                    return None

        except UniqueViolation as exc:
            if (
                    exc.diag.constraint_name
                    == "uq_agent_running_request"
            ):
                raise ConversationBusy() from exc

            raise RequestConflict() from exc

    def history(
            self,
            identity: Identity,
            conversation_id: UUID,
    ) -> list[dict]:

        with get_connection() as conn:
            with conn.cursor(
                    row_factory=dict_row
            ) as cur:

                cur.execute(
                    """
                    SELECT conversation_id
                    FROM agent.conversations
                    WHERE conversation_id = %s
                      AND tenant_id = %s
                      AND user_id = %s
                    """,
                    (
                        conversation_id,
                        identity.tenant_id,
                        identity.user_id,
                    ),
                )

                if cur.fetchone() is None:
                    raise ConversationNotFound()

                cur.execute(
                    """
                    SELECT role, content
                    FROM (
                             SELECT
                                 m.message_id,
                                 m.role,
                                 m.content

                             FROM agent.messages m

                                      JOIN agent.requests r
                                           ON r.request_id = m.request_id

                             WHERE m.conversation_id = %s
                               AND r.tenant_id = %s
                               AND r.user_id = %s
                               AND r.status = 'completed'

                             ORDER BY m.message_id DESC

                                 LIMIT %s
                         ) recent

                    ORDER BY message_id
                    """,
                    (
                        conversation_id,
                        identity.tenant_id,
                        identity.user_id,
                        settings.conversation_history_limit,
                    ),
                )

                return cur.fetchall()

    def finish_request(
            self,
            identity: Identity,
            request_id: UUID,
            status: str,
            result: dict | None = None,
    ):

        if status not in {
            "completed",
            "error",
            "cancelled",
        }:
            raise ValueError("Invalid request status")

        if status == "completed":
            if not result or not result.get("answer"):
                raise ValueError("Missing answer")

        with get_connection() as conn:
            with conn.cursor(
                    row_factory=dict_row
            ) as cur:

                cur.execute(
                    """
                    UPDATE agent.requests

                    SET status = %s,
                        result = %s,
                        finished_at = now()

                    WHERE request_id = %s
                      AND tenant_id = %s
                      AND user_id = %s
                      AND status = 'running'

                        RETURNING
                        conversation_id,
                        user_message
                    """,
                    (
                        status,
                        Jsonb(result)
                        if result is not None
                        else None,
                        request_id,
                        identity.tenant_id,
                        identity.user_id,
                    ),
                )

                row = cur.fetchone()

                if row is None:
                    raise RequestConflict()

                if status == "completed":

                    cur.executemany(
                        """
                        INSERT INTO agent.messages (
                            conversation_id,
                            request_id,
                            role,
                            content
                        )
                        VALUES (%s, %s, %s, %s)
                        """,
                        [
                            (
                                row["conversation_id"],
                                request_id,
                                "user",
                                row["user_message"],
                            ),
                            (
                                row["conversation_id"],
                                request_id,
                                "assistant",
                                result["answer"],
                            ),
                        ],
                    )