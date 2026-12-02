BEGIN;
ALTER TABLE tickets DROP CONSTRAINT tickets_status_check;
ALTER TABLE tickets ADD CONSTRAINT tickets_status_check CHECK(status IN ('pending','waiting','active','finished','cancelled'));
ALTER TABLE tickets ADD COLUMN cancelled_at timestamptz;
ALTER TABLE tickets ADD COLUMN cancelled_by text REFERENCES accounts(id);
CREATE TABLE postponement_requests (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,ticket_id bigint NOT NULL REFERENCES tickets(id),
 account_id text NOT NULL REFERENCES accounts(id),status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','denied')),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),decided_at timestamptz,decided_by text REFERENCES accounts(id),
 swapped_ticket_id bigint REFERENCES tickets(id)
);
CREATE UNIQUE INDEX one_pending_postponement ON postponement_requests(ticket_id) WHERE status='pending';
CREATE TABLE ticket_ratings (
 ticket_id bigint PRIMARY KEY REFERENCES tickets(id),account_id text NOT NULL REFERENCES accounts(id),
 stars integer NOT NULL CHECK(stars BETWEEN 1 AND 5),created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE notifications (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,account_id text NOT NULL REFERENCES accounts(id),
 ticket_id bigint NOT NULL REFERENCES tickets(id),unit_id text NOT NULL REFERENCES units(id),
 event_id bigint NOT NULL REFERENCES event_outbox(id),kind text NOT NULL,title text NOT NULL,message text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),read_at timestamptz,
 UNIQUE(account_id,event_id)
);
CREATE INDEX notifications_inbox ON notifications(account_id,id DESC);
COMMIT;
