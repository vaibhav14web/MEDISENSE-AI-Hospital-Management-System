-- =============================================================================
-- Migration: V006_clinical_lab_results.sql
-- Description: Creates clinical.lab_results table with numeric values for ML
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS clinical.lab_results (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE RESTRICT,
    medical_record_id UUID REFERENCES clinical.medical_records(id) ON DELETE SET NULL,
    test_name VARCHAR(150) NOT NULL,
    test_code VARCHAR(50),
    result_value TEXT NOT NULL,
    numeric_value NUMERIC(12, 4),
    unit VARCHAR(50),
    reference_range VARCHAR(100),
    abnormal_flag BOOLEAN NOT NULL DEFAULT FALSE,
    status VARCHAR(30) NOT NULL DEFAULT 'completed',
    performed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    performed_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_lab_result_status 
        CHECK (status IN ('pending', 'in_progress', 'completed', 'cancelled'))
);

COMMIT;
