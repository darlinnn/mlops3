from app.knowledge.models import Chunk, Document, Identity

def can_access_document(
        document: Document | Chunk,
        identity: Identity,
) -> bool:
    
    # Obsolete documents are excluded
    if document.status != "current":
        return False

    # Public documents are accessible to everyone
    if document.scope == "public":
        return True

    # Tenant isolation
    if document.tenant_id != identity.tenant_id:
        return False

    # Tenant documents are accessible within the tenant
    if document.scope == "tenant":
        return True

    # Operator documents require operator role
    if document.scope == "operator":
        return identity.role == "operator"

    return False


def filter_documents(
        documents: list[Document],
        identity: Identity,
) -> list[Document]:

    return [
        document
        for document in documents
        if can_access_document(document, identity)
    ]