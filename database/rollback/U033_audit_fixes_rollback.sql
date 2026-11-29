-- =============================================================================
-- Rollback: U033_audit_fixes_rollback.sql
-- Description: Reverts V033 audit fixes cleanly
-- =============================================================================

BEGIN;

DROP FUNCTION IF EXISTS clinical.pseudonymize_patient_pii(UUID, UUID);
DROP TRIGGER IF EXISTS trg_immutable_clinical_security_audit_logs ON ai.clinical_security_audit_logs;
DROP TRIGGER IF EXISTS trg_immutable_ai_audit_logs ON ai.ai_audit_logs;
DROP FUNCTION IF EXISTS public.prevent_audit_log_mutation();

DROP TABLE IF EXISTS ai.clinical_security_audit_logs;
DROP TABLE IF EXISTS clinical.triage_escalations;
DROP TABLE IF EXISTS clinical.prescription_safety_overrides;
DROP TABLE IF EXISTS pharmacy.drug_contraindications;

ALTER TABLE clinical.allergies DROP COLUMN IF EXISTS drug_class;
ALTER TABLE pharmacy.medications
    DROP COLUMN IF EXISTS atc_code,
    DROP COLUMN IF EXISTS drug_class,
    DROP COLUMN IF EXISTS max_daily_dose_mg;

ALTER TABLE clinical.vitals
    DROP CONSTRAINT IF EXISTS chk_vitals_consciousness_acvpu,
    DROP CONSTRAINT IF EXISTS chk_vitals_spo2_scale,
    DROP COLUMN IF EXISTS is_on_supplemental_o2,
    DROP COLUMN IF EXISTS consciousness_level,
    DROP COLUMN IF EXISTS spo2_scale;

COMMIT;

