-- =============================================================================
-- Migration: V039_emergency_escalation_idempotency_and_durability.sql
-- Subsystem: CLIN-001 — Emergency Escalation Persistence and Failure Safety
-- Database: PostgreSQL 18 (ai_hms)
-- Author: AI-HMS Clinical Safety & Systems Architecture Team
-- =============================================================================

-- 1. Add idempotency_key and event_hash columns to clinical.triage_escalations
ALTER TABLE clinical.triage_escalations
    ADD COLUMN IF NOT EXISTS idempotency_key VARCHAR(128),
    ADD COLUMN IF NOT EXISTS event_hash VARCHAR(64);

-- 2. Partial unique index to enforce idempotency on explicit idempotency keys
CREATE UNIQUE INDEX IF NOT EXISTS uq_triage_escalation_idempotency
    ON clinical.triage_escalations (idempotency_key)
    WHERE idempotency_key IS NOT NULL;

-- 3. Partial unique index to prevent duplicate active unacknowledged escalations
-- for the same patient and clinical rule, protecting nurse/doctor queue integrity
-- while preserving separate escalations for distinct rules or after acknowledgement.
CREATE UNIQUE INDEX IF NOT EXISTS uq_triage_escalation_active_patient_rule
    ON clinical.triage_escalations (patient_id, triggered_by_rule)
    WHERE status = 'unacknowledged';

-- 4. Comment on table and columns
COMMENT ON COLUMN clinical.triage_escalations.idempotency_key IS
    'Optional client or session-derived idempotency key for reliable retry and deduplication.';
COMMENT ON COLUMN clinical.triage_escalations.event_hash IS
    'Cryptographic SHA-256 hash of patient ID, rule, and session context for duplicate detection.';

