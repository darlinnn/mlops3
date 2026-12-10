from app.knowledge.loader import (
    load_documents,
    load_identities,
)
from app.knowledge.access import filter_documents


def main():
    documents = load_documents()
    identities = load_identities()

    print(f"Total documents: {len(documents)}")

    current = [
        doc for doc in documents
        if doc.status == "current"
    ]

    print(f"Current documents: {len(current)}")
    print(f"Obsolete documents: {len(documents) - len(current)}")
    print(f"Total identities: {len(identities)}")

    print("\nDocuments:")

    for doc in documents:
        print(
            doc.document_id,
            f"v{doc.version}",
            doc.scope,
            doc.tenant_id,
            doc.status,
        )

    print("\nAccess by user:")

    for identity in identities.values():
        accessible = filter_documents(
            documents,
            identity,
        )

        print(
            f"{identity.user_id} | "
            f"{identity.tenant_id} | "
            f"{identity.role} | "
            f"accessible: {len(accessible)}"
        )


if __name__ == "__main__":
    main()