-- =============================================================================
-- Migration: V007_clinical_diagnoses.sql
-- Description: Creates clinical.diagnoses table supporting ICD-10 / SNOMED CT
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS clinical.diagnoses (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE RESTRICT,
    medical_record_id UUID REFERENCES clinical.medical_records(id) ON DELETE SET NULL,
    diagnosis_code VARCHAR(50),
    coding_system VARCHAR(50) NOT NULL DEFAULT 'ICD-10',
    diagnosis_name VARCHAR(255) NOT NULL,
    description TEXT,
    status VARCHAR(30) NOT NULL DEFAULT 'active',
    diagnosed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    diagnosed_by UUID REFERENCES hospital.doctors(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_diagnosis_status 
        CHECK (status IN ('active', 'resolved', 'suspected', 'historical'))
);

-- updated_at trigger
DROP TRIGGER IF EXISTS trg_clinical_diagnoses_updated_at ON clinical.diagnoses;
CREATE TRIGGER trg_clinical_diagnoses_updated_at
    BEFORE UPDATE ON clinical.diagnoses
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

COMMIT;
