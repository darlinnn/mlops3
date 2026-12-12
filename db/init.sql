CREATE EXTENSION IF NOT EXISTS vector;


CREATE TABLE IF NOT EXISTS knowledge_chunks (
                                                chunk_id TEXT PRIMARY KEY,

                                                document_id TEXT NOT NULL,

                                                version INTEGER NOT NULL,

                                                chunk_index INTEGER NOT NULL,

                                                title TEXT NOT NULL,

                                                text TEXT NOT NULL,

                                                scope TEXT NOT NULL
                                                CHECK (scope IN ('public', 'tenant', 'operator')),

    tenant_id TEXT,

    status TEXT NOT NULL
    CHECK (status IN ('current', 'obsolete')),

    source_kind TEXT NOT NULL
    CHECK (source_kind IN ('manual', 'imported_note')),

    embedding VECTOR(384) NOT NULL,

    embedding_model TEXT NOT NULL,

    indexed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (document_id, version, chunk_index),

    CHECK (
(scope = 'public' AND tenant_id IS NULL)
    OR
(scope != 'public' AND tenant_id IS NOT NULL)
    )
    );


CREATE INDEX IF NOT EXISTS idx_knowledge_access
    ON knowledge_chunks (status, tenant_id, scope);


CREATE INDEX IF NOT EXISTS idx_knowledge_document
    ON knowledge_chunks (document_id, version);