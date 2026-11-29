-- =============================================================================
-- Migration: V003_hospital_appointments.sql
-- Description: Creates hospital.appointments table with conflict prevention
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS hospital.appointments (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE RESTRICT,
    doctor_id UUID NOT NULL REFERENCES hospital.doctors(id) ON DELETE RESTRICT,
    scheduled_at TIMESTAMPTZ NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'scheduled',
    reason TEXT,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_appointment_status 
        CHECK (status IN ('scheduled', 'completed', 'cancelled', 'no_show'))
);

-- Business Rule / Conflict Prevention:
-- A doctor cannot have two active appointments (non-cancelled) at the exact same start timestamp.
-- Cancelled appointments do not block rescheduling the slot.
CREATE UNIQUE INDEX IF NOT EXISTS idx_uq_doctor_active_appointment 
    ON hospital.appointments (doctor_id, scheduled_at) 
    WHERE status NOT IN ('cancelled');

-- updated_at trigger
DROP TRIGGER IF EXISTS trg_hospital_appointments_updated_at ON hospital.appointments;
CREATE TRIGGER trg_hospital_appointments_updated_at
    BEFORE UPDATE ON hospital.appointments
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

COMMIT;
