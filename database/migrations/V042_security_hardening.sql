-- database/migrations/V042_security_hardening.sql
-- Milestone 1 (Phase A: Authorization Foundation)
-- Enforces finite nurse shift assignment boundaries and temporal ordering constraint.

BEGIN;

-- 1. Backfill any existing NULL shift_end in clinical.nurse_patient_assignments
UPDATE clinical.nurse_patient_assignments
SET shift_end = shift_start + INTERVAL '8 hours'
WHERE shift_end IS NULL;

-- 2. Alter column shift_end to SET NOT NULL
ALTER TABLE clinical.nurse_patient_assignments
ALTER COLUMN shift_end SET NOT NULL;

-- 3. Add check constraint to ensure temporal ordering: shift_start < shift_end
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'ck_nurse_shift_temporal_order'
          AND conrelid = 'clinical.nurse_patient_assignments'::regclass
    ) THEN
        ALTER TABLE clinical.nurse_patient_assignments
        ADD CONSTRAINT ck_nurse_shift_temporal_order
        CHECK (shift_start < shift_end);
    END IF;
END $$;

-- 4. P1-09: Restrict direct execution of DPDP erasure procedure to authorized database roles
REVOKE EXECUTE ON FUNCTION clinical.pseudonymize_patient_pii(UUID, UUID) FROM PUBLIC;

COMMIT;
