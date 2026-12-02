BEGIN;
ALTER TABLE tickets ADD COLUMN professional_account_id text REFERENCES accounts(id);
ALTER TABLE tickets ADD COLUMN needs_resource_reconciliation boolean NOT NULL DEFAULT false;
UPDATE tickets SET needs_resource_reconciliation=true WHERE status='active' AND resource_id IS NULL;
DROP INDEX tickets_one_active_per_queue;
CREATE UNIQUE INDEX tickets_one_active_resource ON tickets(resource_id) WHERE status='active';
CREATE UNIQUE INDEX tickets_one_active_person ON tickets(professional_account_id) WHERE status='active';
ALTER TABLE tickets ADD CONSTRAINT active_assignment_required CHECK
 (status<>'active' OR needs_resource_reconciliation OR (resource_id IS NOT NULL AND professional_account_id IS NOT NULL));
COMMIT;
