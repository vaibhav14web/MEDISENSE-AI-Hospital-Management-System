-- =============================================================================
-- Rollback: U047_escalation_idempotency_lifecycle_rollback.sql
-- Description: Restores V039 definition of uq_triage_escalation_idempotency.
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

DROP INDEX IF EXISTS clinical.uq_triage_escalation_idempotency;

-- Deduplicate any historical acknowledged idempotency_key values before restoring global index
UPDATE clinical.triage_escalations t
SET idempotency_key = LEFT(t.idempotency_key, 90) || ':hist:' || t.id::text
WHERE t.status <> 'unacknowledged'
  AND t.idempotency_key IS NOT NULL
  AND EXISTS (
      SELECT 1 FROM clinical.triage_escalations o
      WHERE o.idempotency_key = t.idempotency_key
        AND o.id <> t.id
  );

CREATE UNIQUE INDEX IF NOT EXISTS uq_triage_escalation_idempotency
    ON clinical.triage_escalations (idempotency_key)
    WHERE idempotency_key IS NOT NULL;

COMMIT;
