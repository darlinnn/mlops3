CREATE SCHEMA IF NOT EXISTS nimbusdesk;


CREATE TABLE IF NOT EXISTS nimbusdesk.accounts (
                                                   tenant_id TEXT PRIMARY KEY,
                                                   name TEXT NOT NULL,
                                                   plan TEXT NOT NULL,
                                                   region TEXT NOT NULL,
                                                   storage_used_gib NUMERIC NOT NULL
                                                   CHECK (storage_used_gib >= 0),
    storage_limit_gib NUMERIC NOT NULL
    CHECK (storage_limit_gib > 0)
    );


CREATE TABLE IF NOT EXISTS nimbusdesk.identities (
                                                     user_id TEXT PRIMARY KEY,

                                                     tenant_id TEXT NOT NULL
                                                     REFERENCES nimbusdesk.accounts(tenant_id),

    role TEXT NOT NULL
    CHECK (role IN ('user', 'operator')),

    UNIQUE (user_id, tenant_id)
    );


CREATE TABLE IF NOT EXISTS nimbusdesk.service_statuses (
                                                           service_id TEXT NOT NULL,
                                                           region TEXT NOT NULL,

                                                           status TEXT NOT NULL
                                                           CHECK (
                                                           status IN (
                                                           'operational',
                                                           'degraded',
                                                           'outage'
)
    ),

    incident_id TEXT,
    description TEXT NOT NULL,

    PRIMARY KEY (service_id, region)
    );


CREATE TABLE IF NOT EXISTS nimbusdesk.tickets (
                                                  ticket_id TEXT PRIMARY KEY,

                                                  user_id TEXT NOT NULL,
                                                  tenant_id TEXT NOT NULL,

                                                  service_id TEXT NOT NULL,
                                                  subject TEXT NOT NULL,
                                                  description TEXT NOT NULL,

                                                  priority TEXT NOT NULL
                                                  CHECK (priority IN ('P1', 'P2', 'P3')),

    status TEXT NOT NULL
    CHECK (
              status IN (
              'open',
              'in_progress',
              'closed'
                        )
    ),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    FOREIGN KEY (user_id, tenant_id)
    REFERENCES nimbusdesk.identities(user_id, tenant_id)
    );


CREATE INDEX IF NOT EXISTS idx_tickets_owner
    ON nimbusdesk.tickets (tenant_id, user_id);