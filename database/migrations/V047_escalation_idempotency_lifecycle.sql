-- =============================================================================
-- Migration: V047_escalation_idempotency_lifecycle.sql
-- Subsystem: REM-P0-04 / CLIN-001 — Lifecycle-Aware Emergency Escalation Idempotency
-- Database: PostgreSQL 18 (ai_hms / ai_hms_test)
-- Description:
--   Scopes `uq_triage_escalation_idempotency` to active ('unacknowledged')
--   escalations so that acknowledging or resolving an emergency escalation
--   preserves its historical idempotency_key and audit record while allowing
--   subsequent distinct emergency episodes for the same patient and rule to
--   persist cleanly without colliding on historical acknowledged rows.
-- =============================================================================

BEGIN;

DROP INDEX IF EXISTS clinical.uq_triage_escalation_idempotency;

CREATE UNIQUE INDEX IF NOT EXISTS uq_triage_escalation_idempotency
    ON clinical.triage_escalations (idempotency_key)
    WHERE idempotency_key IS NOT NULL AND status = 'unacknowledged';

COMMENT ON INDEX clinical.uq_triage_escalation_idempotency IS
    'Enforces idempotency across active unacknowledged emergency escalations while permitting new escalations after clinical acknowledgement.';

COMMIT;
