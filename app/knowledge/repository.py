import numpy as np

from app.database import get_connection
from app.knowledge.models import Chunk


def replace_knowledge_index(
        chunks: list[Chunk],
        embeddings: np.ndarray,
        embedding_model: str,
) -> int:

    if embeddings.shape != (len(chunks), 384):
        raise ValueError("Invalid embeddings shape")

    sql = """
          INSERT INTO knowledge_chunks (
              chunk_id,
              document_id,
              version,
              chunk_index,
              title,
              text,
              scope,
              tenant_id,
              status,
              source_kind,
              embedding,
              embedding_model
          )
          VALUES (
                     %s, %s, %s, %s,
                     %s, %s, %s, %s,
                     %s, %s, %s, %s
                 ) \
          """

    rows = [
        (
            chunk.chunk_id,
            chunk.document_id,
            chunk.version,
            chunk.chunk_index,
            chunk.title,
            chunk.text,
            chunk.scope,
            chunk.tenant_id,
            chunk.status,
            chunk.source_kind,
            embedding,
            embedding_model,
        )
        for chunk, embedding in zip(
            chunks,
            embeddings,
            strict=True,
        )
    ]

    with get_connection() as conn:

        with conn.cursor() as cursor:

            cursor.execute(
                "DELETE FROM knowledge_chunks"
            )

            cursor.executemany(sql, rows)

    return len(rows)