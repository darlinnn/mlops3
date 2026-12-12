import numpy as np

from app.knowledge.loader import (
    load_documents,
    load_identities,
)
from app.knowledge.chunker import chunk_documents
from app.knowledge.embedder import Embedder

from app.knowledge.retriever import (
    InMemoryRetriever,
    PostgresRetriever,
)


QUERIES = [
    "Какой максимальный размер файла?",
    "Как восстановить удалённый файл?",
    "Как поделиться файлом с коллегами?",
    "Какие ограничения у API?",
    "Какие правила действуют в нашей организации?",
    "Какие инструкции есть для оператора?",
]


def main():

    documents = load_documents()
    chunks = chunk_documents(documents)
    identities = load_identities()

    embedder = Embedder()

    memory_retriever = InMemoryRetriever(
        chunks,
        embedder,
    )

    postgres_retriever = PostgresRetriever(
        embedder,
    )

    total = 0
    matched = 0

    for identity in identities.values():

        for query in QUERIES:

            memory_results = memory_retriever.search(
                query=query,
                identity=identity,
                top_k=5,
            )

            postgres_results = postgres_retriever.search(
                query=query,
                identity=identity,
                top_k=5,
            )

            memory_ids = [
                r.chunk.chunk_id
                for r in memory_results
            ]

            postgres_ids = [
                r.chunk.chunk_id
                for r in postgres_results
            ]

            memory_scores = [
                r.score for r in memory_results
            ]

            postgres_scores = [
                r.score for r in postgres_results
            ]

            same_ids = memory_ids == postgres_ids

            same_scores = same_ids and np.allclose(
                memory_scores,
                postgres_scores,
                atol=1e-5,
            )

            success = same_ids and same_scores

            total += 1
            matched += int(success)

            print(
                f"{'PASS' if success else 'FAIL'} | "
                f"{identity.user_id} | {query}"
            )

            if not success:
                print("NumPy:", memory_ids)
                print("Postgres:", postgres_ids)
                print("NumPy scores:", memory_scores)
                print("Postgres scores:", postgres_scores)

    print(f"\nMatched: {matched}/{total}")

    assert matched == total


if __name__ == "__main__":
    main()