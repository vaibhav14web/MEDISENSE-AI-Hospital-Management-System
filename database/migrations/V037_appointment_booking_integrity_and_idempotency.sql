-- =============================================================================
-- Migration: V037_appointment_booking_integrity_and_idempotency.sql
-- Description: Backend appointment validation, transactional booking integrity,
--              idempotency storage, patient conflict prevention, and appointment
--              lifecycle audit logging (APPT-002)
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

-- 1. Create hospital.idempotency_keys table
CREATE TABLE IF NOT EXISTS hospital.idempotency_keys (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    idempotency_key VARCHAR(128) NOT NULL,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE CASCADE,
    endpoint VARCHAR(255) NOT NULL,
    request_hash VARCHAR(64) NOT NULL,
    response_status INTEGER NOT NULL,
    response_body JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL DEFAULT (NOW() + INTERVAL '24 hours'),

    CONSTRAINT uq_patient_idempotency_key UNIQUE (patient_id, idempotency_key)
);

CREATE INDEX IF NOT EXISTS idx_idempotency_keys_expires_at 
    ON hospital.idempotency_keys (expires_at);

-- 2. Create hospital.appointment_audit_logs table
CREATE TABLE IF NOT EXISTS hospital.appointment_audit_logs (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    appointment_id UUID NOT NULL REFERENCES hospital.appointments(id) ON DELETE CASCADE,
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE CASCADE,
    doctor_id UUID NOT NULL REFERENCES hospital.doctors(id) ON DELETE RESTRICT,
    action VARCHAR(50) NOT NULL, -- 'BOOKED', 'RESCHEDULED', 'CANCELLED', 'COMPLETED'
    previous_scheduled_at TIMESTAMPTZ,
    new_scheduled_at TIMESTAMPTZ,
    previous_status VARCHAR(30),
    new_status VARCHAR(30) NOT NULL,
    actor_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE RESTRICT,
    actor_role VARCHAR(50) NOT NULL,
    reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_appointment_audit_logs_appointment 
    ON hospital.appointment_audit_logs (appointment_id, created_at DESC);

-- 3. Patient conflict prevention partial unique index for active future appointments
-- Preserves existing historical Synthea records while enforcing future slot uniqueness
CREATE UNIQUE INDEX IF NOT EXISTS idx_uq_patient_active_appointment 
    ON hospital.appointments (patient_id, scheduled_at) 
    WHERE status = 'scheduled' AND scheduled_at >= '2026-11-10 00:00:00+00';

COMMIT;

