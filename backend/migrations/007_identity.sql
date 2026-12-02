BEGIN;
ALTER TABLE accounts ADD COLUMN name text NOT NULL DEFAULT '';
ALTER TABLE accounts ADD COLUMN email_verified_at timestamptz;
ALTER TABLE accounts ADD COLUMN token_version bigint NOT NULL DEFAULT 1;
ALTER TABLE accounts ADD COLUMN is_platform boolean NOT NULL DEFAULT false;
UPDATE accounts SET email_verified_at=now() WHERE is_active;
UPDATE accounts a SET name=p.display_name FROM client_profiles p WHERE p.account_id=a.id;
CREATE TABLE identity_tokens (
 id text PRIMARY KEY, token_hash text NOT NULL UNIQUE,
 purpose text NOT NULL CHECK(purpose IN ('verify','reset','invitation')),
 account_id text REFERENCES accounts(id), email text NOT NULL, name text NOT NULL DEFAULT '',
 company_id text REFERENCES companies(id),unit_id text REFERENCES units(id),
 role text,service_ids jsonb NOT NULL DEFAULT '[]',
 expires_at timestamptz NOT NULL, consumed_at timestamptz
);
CREATE TABLE mail_outbox (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, recipient text NOT NULL,
 subject text NOT NULL, body text NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
 sent_at timestamptz, attempts integer NOT NULL DEFAULT 0,
 next_attempt_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE auth_attempts (
 key text PRIMARY KEY, period timestamptz NOT NULL DEFAULT now(), attempts integer NOT NULL DEFAULT 1
);
COMMIT;
