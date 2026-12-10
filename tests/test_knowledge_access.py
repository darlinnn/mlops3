import pytest

from app.knowledge.loader import (
    load_documents,
    load_identities,
)
from app.knowledge.access import filter_documents


@pytest.fixture
def documents():
    return load_documents()


@pytest.fixture
def identities():
    return load_identities()


@pytest.mark.parametrize(
    "user_id",
    ["alice", "anton", "olga", "boris"],
)
def test_no_obsolete_documents(
        documents, identities, user_id
):
    allowed = filter_documents(
        documents,
        identities[user_id],
    )

    assert all(
        doc.status == "current"
        for doc in allowed
    )


@pytest.mark.parametrize(
    "user_id",
    ["alice", "anton", "olga", "boris"],
)
def test_tenant_isolation(
        documents, identities, user_id
):
    identity = identities[user_id]

    allowed = filter_documents(
        documents,
        identity,
    )

    assert all(
        doc.scope == "public"
        or doc.tenant_id == identity.tenant_id
        for doc in allowed
    )


@pytest.mark.parametrize(
    "user_id",
    ["alice", "anton", "boris"],
)
def test_user_cannot_access_operator_documents(
        documents, identities, user_id
):
    allowed = filter_documents(
        documents,
        identities[user_id],
    )

    assert all(
        doc.scope != "operator"
        for doc in allowed
    )


def test_operator_can_access_operator_documents(
        documents, identities
):
    allowed = filter_documents(
        documents,
        identities["olga"],
    )

    assert any(
        doc.document_id == "aurora_operator_note"
        for doc in allowed
    )


@pytest.mark.parametrize(
    "user_id, expected_count",
    [
        ("alice", 20),
        ("anton", 20),
        ("olga", 21),
        ("boris", 20),
    ],
)
def test_accessible_document_count(
        documents,
        identities,
        user_id,
        expected_count,
):
    allowed = filter_documents(
        documents,
        identities[user_id],
    )

    assert len(allowed) == expected_count