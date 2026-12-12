from dataclasses import dataclass

import numpy as np

from app.knowledge.models import Chunk, Identity
from app.knowledge.embedder import Embedder
from app.knowledge.access import can_access_document
from psycopg.rows import dict_row

from app.database import get_connection

@dataclass
class SearchResult:
    chunk: Chunk
    score: float


class InMemoryRetriever:
    def __init__(
            self,
            chunks: list[Chunk],
            embedder: Embedder,
    ):
        self.chunks = chunks
        self.embedder = embedder

        self.embeddings = (
            embedder.embed_chunks(chunks)
        )

    def search(
            self,
            query: str,
            identity: Identity,
            top_k: int = 5,
    ) -> list[SearchResult]:

        if top_k <= 0:
            raise ValueError("top_k must be positive")

        # Select only accessible documents
        indices = [
            i
            for i, chunk in enumerate(self.chunks)
            if can_access_document(chunk, identity)
        ]

        if not indices:
            return []

        query_embedding = (
            self.embedder.embed_query(query)
        )

        # Only accessible embeddings
        allowed_embeddings = self.embeddings[indices]

        # Cosine similarity for normalized vectors
        scores = allowed_embeddings @ query_embedding

        # Sort by descending similarity
        order = np.argsort(-scores)[:top_k]

        return [
            SearchResult(
                chunk=self.chunks[indices[i]],
                score=float(scores[i]),
            )
            for i in order
        ]

class PostgresRetriever:

    def __init__(self, embedder: Embedder):
        self.embedder = embedder

    def search(
            self,
            query: str,
            identity: Identity,
            top_k: int = 5,
    ) -> list[SearchResult]:

        if top_k <= 0:
            raise ValueError("top_k must be positive")

        query_embedding = self.embedder.embed_query(query)

        sql = """
              SELECT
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
                  1 - (embedding <=> %(embedding)s) AS score

              FROM knowledge_chunks

              WHERE status = 'current'

                AND embedding_model = %(embedding_model)s

                AND (
                  scope = 'public'
                      OR (
                      tenant_id = %(tenant_id)s
                          AND (
                          scope = 'tenant'
                              OR (
                              scope = 'operator'
                                  AND %(role)s = 'operator'
                              )
                          )
                      )
                  )

              ORDER BY embedding <=> %(embedding)s,
                  chunk_id

                  LIMIT %(top_k)s \
              """

        params = {
            "embedding": query_embedding,
            "embedding_model": self.embedder.model_name,
            "tenant_id": identity.tenant_id,
            "role": identity.role,
            "top_k": top_k,
        }

        with get_connection() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                cursor.execute(sql, params)
                rows = cursor.fetchall()

        return [
            SearchResult(
                chunk=Chunk.model_validate(row),
                score=float(row["score"]),
            )
            for row in rows
        ]