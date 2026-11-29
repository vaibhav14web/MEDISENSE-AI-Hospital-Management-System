-- =============================================================================
-- Migration: V015_ai_audit_logs.sql
-- Description: Creates ai.ai_audit_logs table for AI operational traceability
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS ai.ai_audit_logs (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    patient_id UUID REFERENCES clinical.patients(id) ON DELETE SET NULL,
    model_version_id UUID REFERENCES ai.ai_model_versions(id) ON DELETE SET NULL,
    request_type VARCHAR(100) NOT NULL,
    input_reference VARCHAR(500),
    output_reference VARCHAR(500),
    status VARCHAR(30) NOT NULL,
    error_message TEXT,
    execution_duration_ms INTEGER,
    ip_address VARCHAR(45),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_ai_audit_status 
        CHECK (status IN ('success', 'failure', 'rejected', 'timeout')),
    CONSTRAINT chk_ai_audit_duration 
        CHECK (execution_duration_ms IS NULL OR execution_duration_ms >= 0)
);

COMMIT;
