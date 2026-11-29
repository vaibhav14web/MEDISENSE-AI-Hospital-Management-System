-- =============================================================================
-- Migration: V043_unique_active_diagnosis.sql
-- Description: Enforces idempotent active diagnosis uniqueness per (patient_id, ICD code, status='active')
-- Author: AI-HMS Clinical Engineering
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

-- 1. Ensure updated_at column exists on clinical.diagnoses for trg_clinical_diagnoses_updated_at
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_schema = 'clinical' AND table_name = 'diagnoses' AND column_name = 'updated_at'
    ) THEN
        ALTER TABLE clinical.diagnoses ADD COLUMN updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW();
    END IF;
END $$;

-- 2. Deduplicate any existing active duplicate diagnoses (retains the earliest diagnosis record)
DELETE FROM clinical.diagnoses d1
WHERE d1.status = 'active'
  AND EXISTS (
    SELECT 1 FROM clinical.diagnoses d2
    WHERE d2.patient_id = d1.patient_id
      AND d2.status = 'active'
      AND d2.diagnosis_code = d1.diagnosis_code
      AND (
        d2.created_at < d1.created_at 
        OR (d2.created_at = d1.created_at AND d2.id < d1.id)
      )
  );

-- 3. Add table unique constraint on (patient_id, diagnosis_code, status)
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'uq_clinical_diagnoses_patient_icd_active'
          AND conrelid = 'clinical.diagnoses'::regclass
    ) THEN
        ALTER TABLE clinical.diagnoses
        ADD CONSTRAINT uq_clinical_diagnoses_patient_icd_active
        UNIQUE (patient_id, diagnosis_code, status);
    END IF;
END $$;

-- 4. Add partial unique index specifically enforcing uniqueness where status = 'active'
CREATE UNIQUE INDEX IF NOT EXISTS uq_clinical_diagnoses_patient_icd_active_idx
ON clinical.diagnoses (patient_id, diagnosis_code)
WHERE status = 'active';

COMMIT;
