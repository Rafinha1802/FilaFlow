BEGIN;
CREATE TABLE forecast_conflict_checks (
 account_id text PRIMARY KEY REFERENCES accounts(id),checked_at timestamptz NOT NULL
);
CREATE TABLE forecast_conflict_alerts (
 account_id text REFERENCES accounts(id), first_ticket bigint REFERENCES tickets(id),
 second_ticket bigint REFERENCES tickets(id),notified_at timestamptz NOT NULL,
 PRIMARY KEY(account_id,first_ticket,second_ticket),CHECK(first_ticket<second_ticket)
);
COMMIT;
