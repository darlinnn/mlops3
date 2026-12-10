from app.knowledge.loader import load_documents
from app.knowledge.chunker import chunk_documents


def main():
    documents = load_documents()
    chunks = chunk_documents(documents)

    print(f"Documents: {len(documents)}")
    print(f"Chunks: {len(chunks)}")

    print("\nChunks:")

    for chunk in chunks:
        print(
            f"{chunk.chunk_id:40} "
            f"words={len(chunk.text.split()):3} "
            f"chars={len(chunk.text):4} "
            f"{chunk.status:10} "
            f"{chunk.source_kind}"
        )

    print(
        "\nMax chunk words:",
        max(len(chunk.text.split()) for chunk in chunks),
    )

    print(
        "Max chunk chars:",
        max(len(chunk.text) for chunk in chunks),
    )

    assert len({c.chunk_id for c in chunks}) == len(chunks)


if __name__ == "__main__":
    main()