-- =============================================================================
-- Migration: V002_updated_at_trigger.sql
-- Description: Creates reusable trigger function and hooks for updated_at
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for auth.users
DROP TRIGGER IF EXISTS trg_auth_users_updated_at ON auth.users;
CREATE TRIGGER trg_auth_users_updated_at
    BEFORE UPDATE ON auth.users
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

-- Trigger for hospital.doctors
DROP TRIGGER IF EXISTS trg_hospital_doctors_updated_at ON hospital.doctors;
CREATE TRIGGER trg_hospital_doctors_updated_at
    BEFORE UPDATE ON hospital.doctors
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

-- Trigger for clinical.patients
DROP TRIGGER IF EXISTS trg_clinical_patients_updated_at ON clinical.patients;
CREATE TRIGGER trg_clinical_patients_updated_at
    BEFORE UPDATE ON clinical.patients
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

COMMIT;
