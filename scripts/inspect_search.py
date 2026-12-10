from app.knowledge.loader import (
    load_documents,
    load_identities,
)
from app.knowledge.chunker import chunk_documents
from app.knowledge.embedder import Embedder
from app.knowledge.retriever import InMemoryRetriever


def main():
    documents = load_documents()
    identities = load_identities()
    chunks = chunk_documents(documents)

    embedder = Embedder()

    retriever = InMemoryRetriever(
        chunks,
        embedder,
    )

    queries = [
        "Какой максимальный размер файла?",
        "Как восстановить удалённый файл?",
        "Как поделиться файлом с коллегами?",
        "Какие ограничения у API?",
        "Какие правила действуют в нашей организации?",
    ]

    identity = identities["alice"]

    for query in queries:
        print("\n" + "=" * 70)
        print("User:", identity.user_id)
        print("Query:", query)

        results = retriever.search(
            query=query,
            identity=identity,
            top_k=3,
        )

        for rank, result in enumerate(results, start=1):
            chunk = result.chunk

            print(
                f"\n{rank}. "
                f"{chunk.chunk_id} "
                f"score={result.score:.4f}"
            )

            print("Title:", chunk.title)
            print("Scope:", chunk.scope)
            print("Source:", chunk.source_kind)
            print("Text:", chunk.text)


if __name__ == "__main__":
    main()