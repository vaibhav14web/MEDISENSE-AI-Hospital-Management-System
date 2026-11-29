-- =============================================================================
-- Migration: V021_clinical_dictations.sql
-- Description: Creates clinical.dictations table linked to prescriptions
--              for voice prescriptions and audio transcript logging (4.6)
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS clinical.dictations (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    prescription_id UUID REFERENCES clinical.prescriptions(id) ON DELETE SET NULL,
    doctor_id UUID NOT NULL REFERENCES hospital.doctors(id) ON DELETE RESTRICT,
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE RESTRICT,
    medical_record_id UUID REFERENCES clinical.medical_records(id) ON DELETE SET NULL,
    audio_file_uri VARCHAR(1024) NOT NULL,
    audio_format VARCHAR(50) NOT NULL DEFAULT 'audio/wav',
    duration_seconds NUMERIC(6, 2),
    raw_transcript TEXT NOT NULL,
    structured_output JSONB DEFAULT '{}'::jsonb,
    confidence NUMERIC(5, 4),
    status VARCHAR(30) NOT NULL DEFAULT 'completed',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_dictation_status 
        CHECK (status IN ('processing', 'completed', 'failed', 'reviewed')),
    CONSTRAINT chk_dictation_confidence 
        CHECK (confidence IS NULL OR (confidence >= 0.0 AND confidence <= 1.0))
);

-- Trigger for updated_at on clinical.dictations
DROP TRIGGER IF EXISTS trg_clinical_dictations_updated_at ON clinical.dictations;
CREATE TRIGGER trg_clinical_dictations_updated_at
    BEFORE UPDATE ON clinical.dictations
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

COMMIT;
