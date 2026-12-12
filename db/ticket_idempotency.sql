ALTER TABLE nimbusdesk.tickets
    ADD COLUMN IF NOT EXISTS idempotency_key TEXT;

ALTER TABLE nimbusdesk.tickets
    ADD COLUMN IF NOT EXISTS request_hash TEXT;

CREATE UNIQUE INDEX IF NOT EXISTS idx_ticket_idempotency
    ON nimbusdesk.tickets (
    tenant_id,
    user_id,
    idempotency_key
    );