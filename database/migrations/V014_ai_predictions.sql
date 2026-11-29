-- =============================================================================
-- Migration: V014_ai_predictions.sql
-- Description: Creates ai.ai_predictions table with full traceability & clinician review
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- NOTE: AI Predictions NEVER automatically become clinical diagnoses.
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS ai.ai_predictions (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE RESTRICT,
    model_version_id UUID NOT NULL REFERENCES ai.ai_model_versions(id) ON DELETE RESTRICT,
    medical_record_id UUID REFERENCES clinical.medical_records(id) ON DELETE SET NULL,
    prediction_type VARCHAR(100) NOT NULL,
    input_reference JSONB NOT NULL,
    prediction JSONB NOT NULL,
    confidence NUMERIC(5, 4),
    probability NUMERIC(5, 4),
    explanation JSONB DEFAULT '{}'::jsonb,
    is_reviewed_by_clinician BOOLEAN NOT NULL DEFAULT FALSE,
    reviewed_by UUID REFERENCES hospital.doctors(id) ON DELETE SET NULL,
    reviewed_at TIMESTAMPTZ,
    review_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_ai_prediction_confidence 
        CHECK (confidence IS NULL OR (confidence >= 0.0 AND confidence <= 1.0)),
    CONSTRAINT chk_ai_prediction_probability 
        CHECK (probability IS NULL OR (probability >= 0.0 AND probability <= 1.0))
);

COMMIT;
