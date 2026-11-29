-- =============================================================================
-- Migration: V018_hospital_doctor_availability_and_appointment_times.sql
-- Description: Adds hospital.doctor_availability table and started_at/ended_at
--              columns on hospital.appointments for scheduling optimizer (4.3)
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

-- 1. Create hospital.doctor_availability
CREATE TABLE IF NOT EXISTS hospital.doctor_availability (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    doctor_id UUID NOT NULL REFERENCES hospital.doctors(id) ON DELETE CASCADE,
    day_of_week SMALLINT NOT NULL CHECK (day_of_week BETWEEN 0 AND 6), -- 0=Sunday, 1=Monday, ..., 6=Saturday
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    slot_duration_minutes INTEGER NOT NULL DEFAULT 15 CHECK (slot_duration_minutes > 0),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    effective_start_date DATE,
    effective_end_date DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_doctor_availability_times 
        CHECK (end_time > start_time),
    CONSTRAINT chk_doctor_availability_effective_dates 
        CHECK (effective_end_date IS NULL OR effective_start_date IS NULL OR effective_end_date >= effective_start_date)
);

-- Trigger for updated_at on hospital.doctor_availability
DROP TRIGGER IF EXISTS trg_hospital_doctor_availability_updated_at ON hospital.doctor_availability;
CREATE TRIGGER trg_hospital_doctor_availability_updated_at
    BEFORE UPDATE ON hospital.doctor_availability
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

-- 2. Add started_at and ended_at columns to hospital.appointments
ALTER TABLE hospital.appointments 
    ADD COLUMN IF NOT EXISTS started_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS ended_at TIMESTAMPTZ;

-- Add check constraint on actual appointment consultation duration
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'chk_appointment_actual_times'
    ) THEN
        ALTER TABLE hospital.appointments
            ADD CONSTRAINT chk_appointment_actual_times 
            CHECK (ended_at IS NULL OR started_at IS NULL OR ended_at >= started_at);
    END IF;
END $$;

COMMIT;
