-- database/migrations/V041_nurse_patient_assignments.sql
-- Step 1 Authorization Remediation: Authoritative nurse-to-patient assignment model.

CREATE TABLE IF NOT EXISTS clinical.nurse_patient_assignments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nurse_user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE RESTRICT,
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE CASCADE,
    assignment_type VARCHAR(50) NOT NULL DEFAULT 'WARD_OPD',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    shift_start TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    shift_end TIMESTAMPTZ,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_nurse_patient_assignments_lookup 
ON clinical.nurse_patient_assignments (nurse_user_id, patient_id, is_active);

CREATE INDEX IF NOT EXISTS idx_nurse_patient_assignments_patient 
ON clinical.nurse_patient_assignments (patient_id, is_active);

-- Seed initial assignment for default nurse Ananya Deshmukh and active hospital nurse
INSERT INTO clinical.nurse_patient_assignments (
    nurse_user_id,
    patient_id,
    assignment_type,
    is_active,
    shift_start,
    shift_end
)
SELECT 
    u.id,
    'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6'::uuid,
    'OPD_TRIAGE',
    TRUE,
    CURRENT_TIMESTAMP - INTERVAL '1 hour',
    CURRENT_TIMESTAMP + INTERVAL '7 hours'
FROM auth.users u
WHERE u.email IN ('nurse@hospital.com', 'nurse.ananya@example.com')
  AND EXISTS (SELECT 1 FROM clinical.patients WHERE id = 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6'::uuid)
ON CONFLICT DO NOTHING;

