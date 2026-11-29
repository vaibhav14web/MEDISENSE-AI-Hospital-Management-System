-- =============================================================================
-- Migration: V004_clinical_medical_records.sql
-- Description: Creates clinical.medical_records (encounters) table
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS clinical.medical_records (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE RESTRICT,
    doctor_id UUID NOT NULL REFERENCES hospital.doctors(id) ON DELETE RESTRICT,
    appointment_id UUID REFERENCES hospital.appointments(id) ON DELETE SET NULL,
    visit_date TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    chief_complaint TEXT NOT NULL,
    clinical_notes TEXT,
    treatment_plan TEXT,
    status VARCHAR(30) NOT NULL DEFAULT 'draft',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_medical_record_status 
        CHECK (status IN ('draft', 'finalized', 'amended'))
);

-- updated_at trigger
DROP TRIGGER IF EXISTS trg_clinical_medical_records_updated_at ON clinical.medical_records;
CREATE TRIGGER trg_clinical_medical_records_updated_at
    BEFORE UPDATE ON clinical.medical_records
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

COMMIT;
