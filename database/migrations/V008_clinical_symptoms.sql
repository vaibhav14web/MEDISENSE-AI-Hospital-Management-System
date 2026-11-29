-- =============================================================================
-- Migration: V008_clinical_symptoms.sql
-- Description: Creates clinical.symptoms table with constrained severity
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS clinical.symptoms (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE RESTRICT,
    medical_record_id UUID REFERENCES clinical.medical_records(id) ON DELETE SET NULL,
    symptom_name VARCHAR(150) NOT NULL,
    description TEXT,
    severity VARCHAR(30) NOT NULL DEFAULT 'mild',
    onset TIMESTAMPTZ,
    duration VARCHAR(100),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_symptom_severity 
        CHECK (severity IN ('mild', 'moderate', 'severe', 'critical'))
);

COMMIT;
