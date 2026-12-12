from uuid import UUID, uuid4

from psycopg.rows import dict_row

from app.database import get_connection
from app.knowledge.models import Identity

from app.memory.models import (
    MemoryItem,
    MemorySearchResult,
    MemoryNotFound,
)


class MemoryRepository:

    def remember(
            self,
            identity: Identity,
            text: str,
            embedding,
            embedding_model: str,
    ) -> MemoryItem:

        memory_id = uuid4()

        with get_connection() as conn:
            with conn.cursor() as cur:

                cur.execute(
                    """
                    INSERT INTO agent.memory_items (
                        memory_id,
                        tenant_id,
                        user_id,
                        current_version
                    )
                    VALUES (%s, %s, %s, 1)
                    """,
                    (
                        memory_id,
                        identity.tenant_id,
                        identity.user_id,
                    ),
                )

                cur.execute(
                    """
                    INSERT INTO agent.memory_versions (
                        memory_id,
                        version,
                        text,
                        embedding,
                        embedding_model
                    )
                    VALUES (%s, 1, %s, %s, %s)
                    """,
                    (
                        memory_id,
                        text,
                        embedding,
                        embedding_model,
                    ),
                )

        return MemoryItem(
            memory_id=memory_id,
            version=1,
            text=text,
        )

    def update(
            self,
            identity: Identity,
            memory_id: UUID,
            text: str,
            embedding,
            embedding_model: str,
    ) -> MemoryItem:

        with get_connection() as conn:
            with conn.cursor(
                    row_factory=dict_row
            ) as cur:

                cur.execute(
                    """
                    SELECT current_version
                    FROM agent.memory_items
                    WHERE memory_id = %s
                      AND tenant_id = %s
                      AND user_id = %s
                      AND deleted_at IS NULL
                        FOR UPDATE
                    """,
                    (
                        memory_id,
                        identity.tenant_id,
                        identity.user_id,
                    ),
                )

                row = cur.fetchone()

                if row is None:
                    raise MemoryNotFound()

                version = row["current_version"] + 1

                cur.execute(
                    """
                    INSERT INTO agent.memory_versions (
                        memory_id,
                        version,
                        text,
                        embedding,
                        embedding_model
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        memory_id,
                        version,
                        text,
                        embedding,
                        embedding_model,
                    ),
                )

                cur.execute(
                    """
                    UPDATE agent.memory_items
                    SET current_version = %s,
                        updated_at = now()
                    WHERE memory_id = %s
                    """,
                    (version, memory_id),
                )

        return MemoryItem(
            memory_id=memory_id,
            version=version,
            text=text,
        )

    def delete(
            self,
            identity: Identity,
            memory_id: UUID,
    ) -> None:

        with get_connection() as conn:
            with conn.cursor() as cur:

                cur.execute(
                    """
                    UPDATE agent.memory_items
                    SET deleted_at = now(),
                        updated_at = now()
                    WHERE memory_id = %s
                      AND tenant_id = %s
                      AND user_id = %s
                      AND deleted_at IS NULL
                        RETURNING memory_id
                    """,
                    (
                        memory_id,
                        identity.tenant_id,
                        identity.user_id,
                    ),
                )

                if cur.fetchone() is None:
                    raise MemoryNotFound()

                cur.execute(
                    """
                    DELETE FROM agent.memory_versions
                    WHERE memory_id = %s
                    """,
                    (memory_id,),
                )

    def search(
            self,
            identity: Identity,
            embedding,
            embedding_model: str,
            top_k: int = 3,
    ) -> list[MemorySearchResult]:

        sql = """
              SELECT
                  m.memory_id,
                  v.version,
                  v.text,
                  1 - (
                      v.embedding <=> %(embedding)s
                      ) AS score

              FROM agent.memory_items m

                       JOIN agent.memory_versions v
                            ON v.memory_id = m.memory_id
                                AND v.version = m.current_version

              WHERE m.tenant_id = %(tenant_id)s
                AND m.user_id = %(user_id)s
                AND m.deleted_at IS NULL
                AND v.embedding IS NOT NULL
                AND v.embedding_model = %(model)s

              ORDER BY
                  v.embedding <=> %(embedding)s,
                  m.memory_id

                  LIMIT %(top_k)s \
              """

        params = {
            "tenant_id": identity.tenant_id,
            "user_id": identity.user_id,
            "embedding": embedding,
            "model": embedding_model,
            "top_k": top_k,
        }

        with get_connection() as conn:
            with conn.cursor(
                    row_factory=dict_row
            ) as cur:

                cur.execute(sql, params)

                return [
                    MemorySearchResult.model_validate(row)
                    for row in cur.fetchall()
                ]

    def rebuild_index(self, embed_text, model_name):

        count = 0

        with get_connection() as conn:
            with conn.cursor(
                    row_factory=dict_row
            ) as cur:

                cur.execute(
                    """
                    SELECT
                        m.memory_id,
                        v.version,
                        v.text

                    FROM agent.memory_items m

                             JOIN agent.memory_versions v
                                  ON v.memory_id = m.memory_id
                                      AND v.version = m.current_version

                    WHERE m.deleted_at IS NULL

                        FOR UPDATE OF m
                    """
                )

                rows = cur.fetchall()

                for row in rows:

                    embedding = embed_text(row["text"])

                    cur.execute(
                        """
                        UPDATE agent.memory_versions
                        SET embedding = %s,
                            embedding_model = %s
                        WHERE memory_id = %s
                          AND version = %s
                        """,
                        (
                            embedding,
                            model_name,
                            row["memory_id"],
                            row["version"],
                        ),
                    )

                    count += 1

        return count