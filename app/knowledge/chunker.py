from app.knowledge.models import Chunk, Document


def split_text(
        text: str,
        chunk_size: int = 150,
        overlap: int = 30,
) -> list[str]:

    if chunk_size <= 0 or not 0 <= overlap < chunk_size:
        raise ValueError("Invalid chunking parameters")

    words = text.split()

    if not words:
        return []

    chunks = []
    step = chunk_size - overlap

    for start in range(0, len(words), step):
        end = start + chunk_size

        chunks.append(" ".join(words[start:end]))

        if end >= len(words):
            break

    return chunks


def chunk_document(
        document: Document,
        chunk_size: int = 150,
        overlap: int = 30,
) -> list[Chunk]:

    parts = split_text(
        document.text,
        chunk_size=chunk_size,
        overlap=overlap,
    )

    return [
        Chunk(
            chunk_id=(
                f"{document.document_id}"
                f"_v{document.version}_{index}"
            ),
            document_id=document.document_id,
            version=document.version,
            chunk_index=index,
            title=document.title,
            text=text,
            scope=document.scope,
            tenant_id=document.tenant_id,
            status=document.status,
            source_kind=document.source_kind,
        )
        for index, text in enumerate(parts)
    ]


def chunk_documents(
        documents: list[Document],
        chunk_size: int = 150,
        overlap: int = 30,
) -> list[Chunk]:

    return [
        chunk
        for document in documents
        for chunk in chunk_document(
            document,
            chunk_size=chunk_size,
            overlap=overlap,
        )
    ]