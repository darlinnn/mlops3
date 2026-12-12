CREATE SCHEMA IF NOT EXISTS agent;

CREATE TABLE IF NOT EXISTS agent.conversations (
                                                   conversation_id UUID PRIMARY KEY,
                                                   tenant_id TEXT NOT NULL,
                                                   user_id TEXT NOT NULL,
                                                   created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    UNIQUE (conversation_id, tenant_id, user_id)
    );

CREATE TABLE IF NOT EXISTS agent.requests (
                                              request_id UUID PRIMARY KEY,
                                              conversation_id UUID NOT NULL,
                                              tenant_id TEXT NOT NULL,
                                              user_id TEXT NOT NULL,

                                              user_message TEXT NOT NULL,

                                              status TEXT NOT NULL DEFAULT 'running'
                                              CHECK (
                                              status IN (
                                              'running',
                                              'completed',
                                              'cancelled',
                                              'error'
)
    ),

    result JSONB,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at TIMESTAMPTZ,

    FOREIGN KEY (
                    conversation_id,
                    tenant_id,
                    user_id
                )
    REFERENCES agent.conversations (
                                       conversation_id,
                                       tenant_id,
                                       user_id
                                   )
    );

-- Only one running request per conversation.
CREATE UNIQUE INDEX IF NOT EXISTS
    uq_agent_running_request
    ON agent.requests (conversation_id)
    WHERE status = 'running';


CREATE TABLE IF NOT EXISTS agent.messages (
                                              message_id BIGSERIAL PRIMARY KEY,

                                              conversation_id UUID NOT NULL
                                              REFERENCES agent.conversations(conversation_id),

    request_id UUID NOT NULL
    REFERENCES agent.requests(request_id),

    role TEXT NOT NULL
    CHECK (role IN ('user', 'assistant')),

    content TEXT NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    UNIQUE (request_id, role)
    );

CREATE INDEX IF NOT EXISTS idx_agent_messages_conversation
    ON agent.messages (
    conversation_id,
    message_id
    );


CREATE TABLE IF NOT EXISTS agent.memory_items (
                                                  memory_id UUID PRIMARY KEY,

                                                  tenant_id TEXT NOT NULL,
                                                  user_id TEXT NOT NULL,

                                                  current_version INTEGER NOT NULL DEFAULT 1,

                                                  deleted_at TIMESTAMPTZ,

                                                  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
    );

CREATE INDEX IF NOT EXISTS idx_agent_memory_owner
    ON agent.memory_items (
    tenant_id,
    user_id
    );


CREATE TABLE IF NOT EXISTS agent.memory_versions (
                                                     memory_id UUID NOT NULL
                                                     REFERENCES agent.memory_items(memory_id),

    version INTEGER NOT NULL,

    text TEXT NOT NULL,

    embedding VECTOR(384),

    embedding_model TEXT NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    PRIMARY KEY (memory_id, version)
    );