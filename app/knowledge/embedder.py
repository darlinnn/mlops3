import numpy as np
from sentence_transformers import SentenceTransformer

from app.knowledge.models import Chunk


class Embedder:
    def __init__(
            self,
            model_name: str = "intfloat/multilingual-e5-small",
            device: str = "cpu",
    ):
        self.model_name = model_name

        self.model = SentenceTransformer(
            model_name,
            device=device,
        )

        self.dimension = self.model.get_embedding_dimension()

    def embed_chunks(
            self,
            chunks: list[Chunk],
    ) -> np.ndarray:

        texts = [
            f"passage: {chunk.title}\n{chunk.text}"
            for chunk in chunks
        ]

        return self.model.encode(
            texts,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

    def embed_query(
            self,
            query: str,
    ) -> np.ndarray:

        return self.model.encode(
            f"query: {query}",
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )