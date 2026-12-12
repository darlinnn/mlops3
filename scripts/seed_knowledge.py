from app.config import settings

from app.knowledge.loader import load_documents
from app.knowledge.chunker import chunk_documents
from app.knowledge.embedder import Embedder

from app.knowledge.repository import (
    replace_knowledge_index,
)


def main():

    documents = load_documents()

    print(f"Documents: {len(documents)}")

    chunks = chunk_documents(documents)

    print(f"Chunks: {len(chunks)}")

    embedder = Embedder(
        model_name=settings.embedding_model,
    )

    embeddings = embedder.embed_chunks(chunks)

    print(f"Embeddings: {embeddings.shape}")

    count = replace_knowledge_index(
        chunks,
        embeddings,
        embedding_model=settings.embedding_model,
    )

    print(f"Stored chunks: {count}")


if __name__ == "__main__":
    main()