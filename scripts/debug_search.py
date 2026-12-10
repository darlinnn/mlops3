from app.knowledge.loader import (
    load_documents,
    load_identities,
)
from app.knowledge.chunker import chunk_documents
from app.knowledge.embedder import Embedder
from app.knowledge.retriever import InMemoryRetriever


def main():
    chunks = chunk_documents(load_documents())
    identities = load_identities()

    retriever = InMemoryRetriever(
        chunks,
        Embedder(),
    )

    queries = [
        "Как поделиться файлом с коллегами?",
        "Как предоставить внутренний доступ к файлу?",
        "Можно ли дать коллегам доступ на чтение?",
    ]

    for query in queries:
        print("\n" + "=" * 70)
        print("Query:", query)

        results = retriever.search(
            query=query,
            identity=identities["alice"],
            top_k=30,
        )

        for rank, result in enumerate(results, start=1):
            print(
                f"{rank:2}. "
                f"{result.score:.4f} "
                f"{result.chunk.document_id:30} "
                f"{result.chunk.title}"
            )


if __name__ == "__main__":
    main()