BEGIN;
-- Preserve the reference known at service start; do not infer legacy values.
ALTER TABLE tickets ADD COLUMN IF NOT EXISTS configured_duration_at_start numeric
 CHECK(configured_duration_at_start>0);
COMMIT;
