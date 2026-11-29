-- =============================================================================
-- Migration: V035_patient_cloud_consent.sql
-- Description: SEC-003: Patient Cloud LLM Consent and Egress Control Schema
--              1. Creates clinical.patient_cloud_consents table to record explicit,
--                 informed, revocable consent for external cloud LLM processing.
--              2. Enforces metadata-only storage (no unnecessary PHI).
--              3. Creates lookup index for instantaneous pre-dispatch consent verification.
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS clinical.patient_cloud_consents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE CASCADE,
    provider VARCHAR(50) NOT NULL,
    purpose VARCHAR(50) NOT NULL DEFAULT 'ALL_PURPOSES',
    status VARCHAR(20) NOT NULL DEFAULT 'GRANTED',
    consent_policy_version VARCHAR(20) NOT NULL DEFAULT 'v1.0',
    granted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_patient_cloud_consents_lookup 
ON clinical.patient_cloud_consents (patient_id, provider, status);

CREATE INDEX IF NOT EXISTS idx_patient_cloud_consents_patient 
ON clinical.patient_cloud_consents (patient_id);

COMMIT;

