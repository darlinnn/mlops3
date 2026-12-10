from dataclasses import dataclass

import numpy as np

from app.knowledge.models import Chunk, Identity
from app.knowledge.embedder import Embedder
from app.knowledge.access import can_access_document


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