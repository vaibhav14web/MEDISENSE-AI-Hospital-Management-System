-- =============================================================================
-- Migration: V040_distributed_emergency_locks.sql
-- Subsystem: CLIN-001 â€” Distributed Emergency Lock Reliability
-- Database: PostgreSQL 18 (ai_hms)
-- Author: AI-HMS Clinical Safety & Systems Architecture Team
-- =============================================================================

-- 1. Create table for cross-worker shared emergency circuit-breaker locks
CREATE TABLE IF NOT EXISTS clinical.emergency_circuit_breaker_locks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE CASCADE,
    event_id UUID NOT NULL,
    reason VARCHAR(255) NOT NULL,
    persistence_failed BOOLEAN NOT NULL DEFAULT TRUE,
    lifecycle_status VARCHAR(32) NOT NULL DEFAULT 'PERSISTENCE_FAILED',
    worker_id VARCHAR(128),
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    acknowledged_at TIMESTAMPTZ,
    acknowledged_by UUID REFERENCES auth.users(id),
    resolved_at TIMESTAMPTZ,
    resolved_by UUID REFERENCES auth.users(id),
    expires_at TIMESTAMPTZ,
    requires_clinical_review BOOLEAN NOT NULL DEFAULT FALSE,
    status VARCHAR(32) NOT NULL DEFAULT 'active'
);

-- 2. Partial unique index to enforce that a patient has at most ONE active lock at a time,
-- providing atomic deduplication across concurrent workers.
CREATE UNIQUE INDEX IF NOT EXISTS uq_emergency_lock_active_patient
    ON clinical.emergency_circuit_breaker_locks (patient_id)
    WHERE status = 'active';

-- 3. Indexes for rapid status lookups, event correlation, and cleanup queries
CREATE INDEX IF NOT EXISTS idx_emergency_lock_patient_status
    ON clinical.emergency_circuit_breaker_locks (patient_id, status);

CREATE INDEX IF NOT EXISTS idx_emergency_lock_event_id
    ON clinical.emergency_circuit_breaker_locks (event_id);

CREATE INDEX IF NOT EXISTS idx_emergency_lock_created_at
    ON clinical.emergency_circuit_breaker_locks (created_at DESC);

-- 4. Comment on table and columns
COMMENT ON TABLE clinical.emergency_circuit_breaker_locks IS
    'Authoritative cross-worker shared emergency lock store for fail-closed circuit breaker protection.';
COMMENT ON COLUMN clinical.emergency_circuit_breaker_locks.persistence_failed IS
    'True if emergency escalation persistence failed; triggers fail-closed booking block.';
COMMENT ON COLUMN clinical.emergency_circuit_breaker_locks.requires_clinical_review IS
    'Flagged true when lock age exceeds advisory threshold without authorized clinician resolution; never expires silently.';

