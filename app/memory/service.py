from uuid import UUID

from app.config import settings

from app.knowledge.models import Identity, Chunk
from app.knowledge.embedder import Embedder

from app.memory.repository import MemoryRepository


class MemoryService:

    def __init__(
            self,
            repository: MemoryRepository,
            embedder: Embedder,
    ):
        self.repository = repository
        self.embedder = embedder

    @staticmethod
    def validate_text(text: str) -> str:

        text = text.strip()

        if not text:
            raise ValueError("Memory text is empty")

        if len(text) > settings.memory_max_text_length:
            raise ValueError("Memory text is too long")

        return text

    def embed_text(self, text: str):

        # Reuse the existing passage embedding pipeline.
        chunk = Chunk(
            chunk_id="memory",
            document_id="memory",
            version=1,
            chunk_index=0,
            title="",
            text=text,
            scope="public",
            tenant_id=None,
            status="current",
            source_kind="manual",
        )

        return self.embedder.embed_chunks([chunk])[0]

    def remember(
            self,
            identity: Identity,
            text: str,
    ):

        text = self.validate_text(text)

        return self.repository.remember(
            identity=identity,
            text=text,
            embedding=self.embed_text(text),
            embedding_model=self.embedder.model_name,
        )

    def update(
            self,
            identity: Identity,
            memory_id: UUID,
            text: str,
    ):

        text = self.validate_text(text)

        return self.repository.update(
            identity=identity,
            memory_id=memory_id,
            text=text,
            embedding=self.embed_text(text),
            embedding_model=self.embedder.model_name,
        )

    def delete(
            self,
            identity: Identity,
            memory_id: UUID,
    ):

        self.repository.delete(
            identity=identity,
            memory_id=memory_id,
        )

    def search(
            self,
            identity: Identity,
            query: str,
    ):

        return self.repository.search(
            identity=identity,
            embedding=self.embedder.embed_query(query),
            embedding_model=self.embedder.model_name,
            top_k=settings.memory_top_k,
        )

    def rebuild_index(self):

        return self.repository.rebuild_index(
            embed_text=self.embed_text,
            model_name=self.embedder.model_name,
        )