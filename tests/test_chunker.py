import pytest

from app.knowledge.chunker import (
    split_text,
    chunk_document,
    chunk_documents,
)
from app.knowledge.loader import load_documents


def test_empty_text():
    assert split_text("") == []


def test_short_text():
    text = "This is a short document"

    assert split_text(text) == [text]


def test_long_text():
    text = " ".join(["word"] * 390)

    chunks = split_text(
        text,
        chunk_size=150,
        overlap=30,
    )

    assert len(chunks) == 3

    assert all(
        len(chunk.split()) <= 150
        for chunk in chunks
    )


def test_overlap():
    text = " ".join(str(i) for i in range(300))

    chunks = split_text(
        text,
        chunk_size=150,
        overlap=30,
    )

    assert (
            chunks[0].split()[-30:]
            == chunks[1].split()[:30]
    )


@pytest.mark.parametrize(
    "chunk_size, overlap",
    [
        (0, 0),
        (100, 100),
        (100, 150),
        (100, -1),
    ],
)
def test_invalid_parameters(chunk_size, overlap):
    with pytest.raises(ValueError):
        split_text(
            "Some text",
            chunk_size=chunk_size,
            overlap=overlap,
        )


def test_unique_chunk_ids():
    chunks = chunk_documents(load_documents())

    ids = [chunk.chunk_id for chunk in chunks]

    assert len(ids) == len(set(ids))


def test_metadata_preserved():
    for document in load_documents():
        chunks = chunk_document(document)

        for chunk in chunks:
            assert chunk.document_id == document.document_id
            assert chunk.version == document.version
            assert chunk.scope == document.scope
            assert chunk.tenant_id == document.tenant_id
            assert chunk.status == document.status
            assert chunk.source_kind == document.source_kind


def test_deterministic_chunk_ids():
    documents = load_documents()

    first = chunk_documents(documents)
    second = chunk_documents(documents)

    assert (
            [c.chunk_id for c in first]
            == [c.chunk_id for c in second]
    )