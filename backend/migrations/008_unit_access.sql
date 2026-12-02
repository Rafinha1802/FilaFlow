BEGIN;
ALTER TABLE companies ADD COLUMN document_type text CHECK(document_type IN ('cpf','cnpj'));
CREATE TABLE unit_access_codes (
 id text PRIMARY KEY,unit_id text NOT NULL REFERENCES units(id),code_hash text NOT NULL UNIQUE,
 issued_at timestamptz NOT NULL DEFAULT clock_timestamp(),expires_at timestamptz NOT NULL,
 revoked_at timestamptz, CHECK(expires_at>issued_at)
);
CREATE INDEX unit_access_recent ON unit_access_codes(unit_id,expires_at DESC);
CREATE TABLE client_unit_access (
 account_id text REFERENCES client_profiles(account_id),unit_id text REFERENCES units(id),
 access_code_id text NOT NULL REFERENCES unit_access_codes(id),PRIMARY KEY(account_id,unit_id)
);
ALTER TABLE queues ADD COLUMN version bigint NOT NULL DEFAULT 1;
CREATE UNIQUE INDEX tickets_client_open_service ON tickets(client_account_id,service_id)
 WHERE client_account_id IS NOT NULL AND status IN ('pending','waiting','active');
CREATE TABLE operation_requests (
 account_id text REFERENCES accounts(id),request_id uuid,service_id text REFERENCES unit_services(id),
 ticket_id bigint REFERENCES tickets(id),PRIMARY KEY(account_id,request_id)
);
CREATE TABLE event_outbox (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,account_id text REFERENCES accounts(id),
 unit_id text REFERENCES units(id),queue_id text REFERENCES queues(id),ticket_id bigint REFERENCES tickets(id),
 event_type text NOT NULL,payload jsonb NOT NULL DEFAULT '{}',created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE ticket_events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,ticket_id bigint NOT NULL REFERENCES tickets(id),
 actor_id text REFERENCES accounts(id),event_type text NOT NULL,created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 details jsonb NOT NULL DEFAULT '{}'
);
COMMIT;
