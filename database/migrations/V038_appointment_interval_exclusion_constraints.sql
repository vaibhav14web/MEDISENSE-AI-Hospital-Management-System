-- =============================================================================
-- Migration: V038_appointment_interval_exclusion_constraints.sql
-- Description: Database-level appointment interval overlap protection using
--              PostgreSQL GiST exclusion constraints on half-open timestamp
--              ranges [scheduled_at, scheduled_end_at).
--              Enforces strict doctor and patient non-overlapping active
--              consultation intervals (APPT-002 Final Remediation).
-- Engine: PostgreSQL 18
-- Prerequisite: btree_gist extension
-- =============================================================================

BEGIN;

-- 1. Ensure btree_gist extension is available for scalar equality comparisons with GiST
CREATE EXTENSION IF NOT EXISTS btree_gist;

-- 2. Schema Evolution: Add duration_minutes and scheduled_end_at columns
ALTER TABLE hospital.appointments 
    ADD COLUMN IF NOT EXISTS duration_minutes INTEGER NOT NULL DEFAULT 20;

ALTER TABLE hospital.appointments 
    ADD COLUMN IF NOT EXISTS scheduled_end_at TIMESTAMPTZ;

-- 3. Backfill scheduled_end_at for existing records
UPDATE hospital.appointments
SET scheduled_end_at = scheduled_at + make_interval(mins => COALESCE(duration_minutes, 20))
WHERE scheduled_end_at IS NULL;

ALTER TABLE hospital.appointments 
    ALTER COLUMN scheduled_end_at SET NOT NULL;

-- 4. Create trigger to maintain scheduled_end_at and validate duration
CREATE OR REPLACE FUNCTION hospital.set_appointment_interval()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.duration_minutes IS NULL OR NEW.duration_minutes <= 0 THEN
        NEW.duration_minutes := 20;
    END IF;

    IF NEW.scheduled_end_at IS NULL OR NEW.scheduled_end_at <= NEW.scheduled_at THEN
        NEW.scheduled_end_at := NEW.scheduled_at + make_interval(mins => NEW.duration_minutes);
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_appointments_set_scheduled_end ON hospital.appointments;
CREATE TRIGGER trg_appointments_set_scheduled_end
BEFORE INSERT OR UPDATE OF scheduled_at, duration_minutes, scheduled_end_at
ON hospital.appointments
FOR EACH ROW
EXECUTE FUNCTION hospital.set_appointment_interval();

-- 5. Audit & Conflict Quarantine Table
-- Safely archives details of detected conflicting records without silent deletion
CREATE TABLE IF NOT EXISTS hospital.appointment_conflict_quarantine (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    conflict_type VARCHAR(50) NOT NULL, -- 'DOCTOR_INTERVAL_OVERLAP', 'PATIENT_INTERVAL_OVERLAP'
    primary_appointment_id UUID NOT NULL REFERENCES hospital.appointments(id) ON DELETE CASCADE,
    conflicting_appointment_id UUID NOT NULL REFERENCES hospital.appointments(id) ON DELETE CASCADE,
    doctor_id UUID NOT NULL REFERENCES hospital.doctors(id) ON DELETE CASCADE,
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE CASCADE,
    scheduled_at_1 TIMESTAMPTZ NOT NULL,
    scheduled_end_at_1 TIMESTAMPTZ NOT NULL,
    scheduled_at_2 TIMESTAMPTZ NOT NULL,
    scheduled_end_at_2 TIMESTAMPTZ NOT NULL,
    resolution_action VARCHAR(50) NOT NULL DEFAULT 'CANCELLED_DUPLICATE',
    audit_notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_appt_conflict_quarantine_detected 
    ON hospital.appointment_conflict_quarantine (detected_at DESC);

-- 6. Detect and Record Existing Active Appointment Conflicts
-- Detect doctor overlapping active appointments
INSERT INTO hospital.appointment_conflict_quarantine (
    conflict_type, primary_appointment_id, conflicting_appointment_id,
    doctor_id, patient_id, scheduled_at_1, scheduled_end_at_1,
    scheduled_at_2, scheduled_end_at_2, resolution_action, audit_notes
)
SELECT 
    'DOCTOR_INTERVAL_OVERLAP' AS conflict_type,
    a1.id AS primary_appointment_id,
    a2.id AS conflicting_appointment_id,
    a1.doctor_id,
    a2.patient_id,
    a1.scheduled_at AS scheduled_at_1,
    a1.scheduled_end_at AS scheduled_end_at_1,
    a2.scheduled_at AS scheduled_at_2,
    a2.scheduled_end_at AS scheduled_end_at_2,
    'CANCELLED_DUPLICATE' AS resolution_action,
    'Conflicting doctor interval detected during V038 migration. Conflicting secondary appointment marked cancelled.' AS audit_notes
FROM hospital.appointments a1
JOIN hospital.appointments a2 
    ON a1.doctor_id = a2.doctor_id 
   AND a1.id < a2.id
WHERE a1.status = 'scheduled' 
  AND a2.status = 'scheduled'
  AND tstzrange(a1.scheduled_at, a1.scheduled_end_at, '[)') &&
      tstzrange(a2.scheduled_at, a2.scheduled_end_at, '[)')
ON CONFLICT DO NOTHING;

-- Detect patient overlapping active appointments
INSERT INTO hospital.appointment_conflict_quarantine (
    conflict_type, primary_appointment_id, conflicting_appointment_id,
    doctor_id, patient_id, scheduled_at_1, scheduled_end_at_1,
    scheduled_at_2, scheduled_end_at_2, resolution_action, audit_notes
)
SELECT 
    'PATIENT_INTERVAL_OVERLAP' AS conflict_type,
    a1.id AS primary_appointment_id,
    a2.id AS conflicting_appointment_id,
    a2.doctor_id,
    a1.patient_id,
    a1.scheduled_at AS scheduled_at_1,
    a1.scheduled_end_at AS scheduled_end_at_1,
    a2.scheduled_at AS scheduled_at_2,
    a2.scheduled_end_at AS scheduled_end_at_2,
    'CANCELLED_DUPLICATE' AS resolution_action,
    'Conflicting patient interval detected during V038 migration. Conflicting secondary appointment marked cancelled.' AS audit_notes
FROM hospital.appointments a1
JOIN hospital.appointments a2 
    ON a1.patient_id = a2.patient_id 
   AND a1.id < a2.id
WHERE a1.status = 'scheduled' 
  AND a2.status = 'scheduled'
  AND tstzrange(a1.scheduled_at, a1.scheduled_end_at, '[)') &&
      tstzrange(a2.scheduled_at, a2.scheduled_end_at, '[)')
ON CONFLICT DO NOTHING;

-- 7. Conflict Resolution Procedure:
-- Audited cancellation of conflicting secondary records to release intervals
-- Records are NOT deleted; audit logs are recorded in hospital.appointment_audit_logs.
DO $$
DECLARE
    rec RECORD;
    sys_actor_id UUID;
BEGIN
    -- Resolve system actor from auth.users (first admin or system user)
    SELECT u.id INTO sys_actor_id 
    FROM auth.users u 
    JOIN auth.roles r ON r.id = u.role_id 
    WHERE r.name = 'ADMIN' 
    ORDER BY u.created_at ASC 
    LIMIT 1;

    IF sys_actor_id IS NULL THEN
        SELECT id INTO sys_actor_id FROM auth.users LIMIT 1;
    END IF;

    FOR rec IN 
        SELECT DISTINCT conflicting_appointment_id AS appt_id
        FROM hospital.appointment_conflict_quarantine
        WHERE resolution_action = 'CANCELLED_DUPLICATE'
    LOOP
        -- Update appointment status to cancelled with explicit provenance in notes
        UPDATE hospital.appointments
        SET status = 'cancelled',
            notes = COALESCE(notes, '') || ' [V038 Migration Conflict Resolution: Quarantined duplicate overlapping booking]',
            updated_at = NOW()
        WHERE id = rec.appt_id AND status = 'scheduled';

        -- Insert audit log entry
        INSERT INTO hospital.appointment_audit_logs (
            id, appointment_id, patient_id, doctor_id, action,
            previous_scheduled_at, new_scheduled_at, previous_status, new_status,
            actor_id, actor_role, reason, created_at
        )
        SELECT 
            uuidv4(), a.id, a.patient_id, a.doctor_id, 'CANCELLED',
            a.scheduled_at, NULL, 'scheduled', 'cancelled',
            sys_actor_id, 'SYSTEM_MIGRATION',
            'V038 Migration Conflict Resolution: Reconciled overlapping active booking interval into quarantine.',
            NOW()
        FROM hospital.appointments a
        WHERE a.id = rec.appt_id;
    END LOOP;
END $$;

-- 8. Verify No Active Conflicts Remain Before Applying Constraints
DO $$
DECLARE
    remaining_conflicts INTEGER;
BEGIN
    SELECT count(*) INTO remaining_conflicts
    FROM hospital.appointments a1
    JOIN hospital.appointments a2 
        ON (a1.doctor_id = a2.doctor_id OR a1.patient_id = a2.patient_id) 
       AND a1.id < a2.id
    WHERE a1.status = 'scheduled' 
      AND a2.status = 'scheduled'
      AND tstzrange(a1.scheduled_at, a1.scheduled_end_at, '[)') &&
          tstzrange(a2.scheduled_at, a2.scheduled_end_at, '[)');

    IF remaining_conflicts > 0 THEN
        RAISE EXCEPTION 'V038 Migration Aborted: % conflicting scheduled appointment intervals remain unresolved.', remaining_conflicts;
    END IF;
END $$;

-- 9. PostgreSQL GiST Exclusion Constraints
-- Doctor interval overlap prevention on active (scheduled) appointments
ALTER TABLE hospital.appointments
    DROP CONSTRAINT IF EXISTS ex_doctor_active_appointment;

ALTER TABLE hospital.appointments
    ADD CONSTRAINT ex_doctor_active_appointment
    EXCLUDE USING gist (
        doctor_id WITH =,
        tstzrange(scheduled_at, scheduled_end_at, '[)') WITH &&
    ) WHERE (status = 'scheduled');

-- Patient interval overlap prevention on active (scheduled) appointments
ALTER TABLE hospital.appointments
    DROP CONSTRAINT IF EXISTS ex_patient_active_appointment;

ALTER TABLE hospital.appointments
    ADD CONSTRAINT ex_patient_active_appointment
    EXCLUDE USING gist (
        patient_id WITH =,
        tstzrange(scheduled_at, scheduled_end_at, '[)') WITH &&
    ) WHERE (status = 'scheduled');

COMMIT;
