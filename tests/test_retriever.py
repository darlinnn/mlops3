import numpy as np
import pytest

from app.knowledge.loader import (
    load_documents,
    load_identities,
)
from app.knowledge.chunker import chunk_documents
from app.knowledge.retriever import InMemoryRetriever


class FakeEmbedder:

    def embed_chunks(self, chunks):
        return np.ones(
            (len(chunks), 4),
            dtype=np.float32,
        ) / 2

    def embed_query(self, query):
        return np.ones(
            4,
            dtype=np.float32,
        ) / 2


@pytest.fixture
def retriever():
    chunks = chunk_documents(load_documents())

    return InMemoryRetriever(
        chunks,
        FakeEmbedder(),
    )


@pytest.fixture
def identities():
    return load_identities()


def test_top_k(retriever, identities):
    results = retriever.search(
        query="test query",
        identity=identities["alice"],
        top_k=3,
    )

    assert len(results) == 3


def test_invalid_top_k(retriever, identities):
    with pytest.raises(ValueError):
        retriever.search(
            query="test query",
            identity=identities["alice"],
            top_k=0,
        )


@pytest.mark.parametrize(
    "user_id",
    ["alice", "anton", "olga", "boris"],
)
def test_search_access_control(
        retriever,
        identities,
        user_id,
):
    identity = identities[user_id]

    results = retriever.search(
        query="test query",
        identity=identity,
        top_k=100,
    )

    for result in results:
        chunk = result.chunk

        assert chunk.status == "current"

        assert (
                chunk.scope == "public"
                or chunk.tenant_id == identity.tenant_id
        )

        if chunk.scope == "operator":
            assert identity.role == "operator"


@pytest.mark.parametrize(
    "user_id, expected_count",
    [
        ("alice", 20),
        ("anton", 20),
        ("olga", 21),
        ("boris", 20),
    ],
)
def test_search_result_count(
        retriever,
        identities,
        user_id,
        expected_count,
):
    results = retriever.search(
        query="test query",
        identity=identities[user_id],
        top_k=100,
    )

    assert len(results) == expected_count


def test_scores_sorted(retriever, identities):
    results = retriever.search(
        query="test query",
        identity=identities["alice"],
        top_k=10,
    )

    scores = [result.score for result in results]

    assert scores == sorted(scores, reverse=True)