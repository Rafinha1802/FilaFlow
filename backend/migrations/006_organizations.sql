BEGIN;
CREATE TABLE companies (
 id text PRIMARY KEY, name text NOT NULL CHECK (btrim(name) <> ''),
 document text, owner_document text, is_active boolean NOT NULL DEFAULT true,
 created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE units ADD COLUMN company_id text REFERENCES companies(id);
ALTER TABLE units ADD COLUMN timezone text NOT NULL DEFAULT 'America/Sao_Paulo';
ALTER TABLE units ADD COLUMN is_active boolean NOT NULL DEFAULT true;
-- Deliberately do not merge organizations by a display name.
INSERT INTO companies(id,name) SELECT 'legacy:' || id,company_name FROM units;
UPDATE units SET company_id='legacy:' || id;
ALTER TABLE units ALTER COLUMN company_id SET NOT NULL;
CREATE TABLE company_memberships (
 account_id text REFERENCES accounts(id), company_id text REFERENCES companies(id),
 role text NOT NULL CHECK(role IN ('owner','admin')),
 PRIMARY KEY(account_id,company_id)
);
-- Existing admins keep their unit scope; ownership needs explicit reconciliation.
CREATE TABLE unit_services (
 id text PRIMARY KEY, unit_id text NOT NULL REFERENCES units(id),
 name text NOT NULL CHECK(btrim(name) <> ''),
 default_duration_minutes numeric NOT NULL DEFAULT 15 CHECK(default_duration_minutes > 0),
 is_active boolean NOT NULL DEFAULT true
);
ALTER TABLE queues ADD COLUMN service_id text REFERENCES unit_services(id);
INSERT INTO unit_services(id,unit_id,name)
 SELECT 'legacy:' || q.id,qu.unit_id,q.service_name FROM queues q JOIN queue_units qu ON qu.queue_id=q.id;
UPDATE queues SET service_id='legacy:' || id;
ALTER TABLE queues ADD CONSTRAINT queues_one_per_service UNIQUE(service_id);
CREATE TABLE resources (
 id text PRIMARY KEY, account_id text NOT NULL REFERENCES accounts(id),
 unit_id text NOT NULL REFERENCES units(id), name text NOT NULL,
 is_active boolean NOT NULL DEFAULT true,is_paused boolean NOT NULL DEFAULT false,
 UNIQUE(account_id,unit_id)
);
CREATE TABLE resource_services (
 resource_id text REFERENCES resources(id),service_id text REFERENCES unit_services(id),
 PRIMARY KEY(resource_id,service_id)
);
INSERT INTO resources(id,account_id,unit_id,name)
 SELECT DISTINCT 'legacy:' || pq.account_id || ':' || qu.unit_id,pq.account_id,qu.unit_id,pq.account_id
 FROM professional_queues pq JOIN queue_units qu ON qu.queue_id=pq.queue_id;
INSERT INTO resource_services SELECT 'legacy:' || pq.account_id || ':' || qu.unit_id,q.service_id
 FROM professional_queues pq JOIN queues q ON q.id=pq.queue_id JOIN queue_units qu ON qu.queue_id=q.id;
ALTER TABLE tickets ADD COLUMN service_id text REFERENCES unit_services(id);
UPDATE tickets t SET service_id=q.service_id FROM queues q WHERE q.id=t.queue_id;
ALTER TABLE tickets ADD COLUMN version bigint NOT NULL DEFAULT 1;
ALTER TABLE tickets ADD COLUMN resource_id text REFERENCES resources(id);
ALTER TABLE tickets ADD COLUMN order_key numeric;
UPDATE tickets SET order_key=id;
ALTER TABLE tickets ALTER COLUMN order_key SET NOT NULL;
ALTER TABLE tickets ADD COLUMN source text NOT NULL DEFAULT 'legacy';
COMMIT;
