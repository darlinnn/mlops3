import numpy as np

from app.knowledge.loader import load_documents
from app.knowledge.chunker import chunk_documents
from app.knowledge.embedder import Embedder


def main():
    documents = load_documents()
    chunks = chunk_documents(documents)

    embedder = Embedder()

    embeddings = embedder.embed_chunks(chunks)

    print("Model:", embedder.model_name)
    print("Dimension:", embedder.dimension)
    print("Chunks:", len(chunks))
    print("Embeddings shape:", embeddings.shape)
    print("Data type:", embeddings.dtype)

    print("\nFirst embedding:")
    print(embeddings[0][:10])

    norms = np.linalg.norm(embeddings, axis=1)

    print("\nMin norm:", norms.min())
    print("Max norm:", norms.max())

    query = "Какой максимальный размер файла?"

    query_embedding = embedder.embed_query(query)

    print("\nQuery:", query)
    print("Query shape:", query_embedding.shape)

    assert embeddings.shape == (len(chunks), 384)
    assert query_embedding.shape == (384,)
    assert np.allclose(norms, 1.0)


if __name__ == "__main__":
    main()