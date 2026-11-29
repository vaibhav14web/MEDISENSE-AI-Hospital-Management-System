-- =============================================================================
-- Migration: V011_clinical_prescriptions.sql
-- Description: Creates clinical.prescriptions linking patients, doctors & formulary
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS clinical.prescriptions (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE RESTRICT,
    doctor_id UUID NOT NULL REFERENCES hospital.doctors(id) ON DELETE RESTRICT,
    medical_record_id UUID REFERENCES clinical.medical_records(id) ON DELETE SET NULL,
    medication_id UUID NOT NULL REFERENCES pharmacy.medications(id) ON DELETE RESTRICT,
    dosage VARCHAR(100) NOT NULL,
    frequency VARCHAR(100) NOT NULL,
    route VARCHAR(50) NOT NULL DEFAULT 'Oral',
    duration VARCHAR(50) NOT NULL,
    instructions TEXT,
    start_date DATE NOT NULL DEFAULT CURRENT_DATE,
    end_date DATE,
    status VARCHAR(30) NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_prescription_status 
        CHECK (status IN ('active', 'completed', 'discontinued', 'cancelled')),
    CONSTRAINT chk_prescription_dates 
        CHECK (end_date IS NULL OR end_date >= start_date)
);

-- updated_at trigger
DROP TRIGGER IF EXISTS trg_clinical_prescriptions_updated_at ON clinical.prescriptions;
CREATE TRIGGER trg_clinical_prescriptions_updated_at
    BEFORE UPDATE ON clinical.prescriptions
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

COMMIT;
