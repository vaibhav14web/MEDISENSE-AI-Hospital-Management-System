-- =============================================================================
-- Migration: V033_audit_fixes_clinical_safety_security_and_rag.sql
-- Description: Resolves clinical safety, NEWS2 completeness, drug-class/lab/disease
--              contraindication rules, immutable audit logs, and triage escalation
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

-- -----------------------------------------------------------------------------
-- 1. RCP NEWS2 COMPLETENESS ON clinical.vitals (ACVPU, Supplemental O2, SpO2 Scale)
-- -----------------------------------------------------------------------------
ALTER TABLE clinical.vitals
    ADD COLUMN IF NOT EXISTS is_on_supplemental_o2 BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS consciousness_level VARCHAR(10) NOT NULL DEFAULT 'A',
    ADD COLUMN IF NOT EXISTS spo2_scale SMALLINT NOT NULL DEFAULT 1;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'chk_vitals_consciousness_acvpu'
    ) THEN
        ALTER TABLE clinical.vitals
            ADD CONSTRAINT chk_vitals_consciousness_acvpu
            CHECK (consciousness_level IN ('A', 'C', 'V', 'P', 'U'));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'chk_vitals_spo2_scale'
    ) THEN
        ALTER TABLE clinical.vitals
            ADD CONSTRAINT chk_vitals_spo2_scale
            CHECK (spo2_scale IN (1, 2));
    END IF;
END $$;

-- -----------------------------------------------------------------------------
-- 2. DRUG CLASS, ATC CODE & MAX DAILY DOSE ON pharmacy.medications & clinical.allergies
-- -----------------------------------------------------------------------------
ALTER TABLE pharmacy.medications
    ADD COLUMN IF NOT EXISTS atc_code VARCHAR(20),
    ADD COLUMN IF NOT EXISTS drug_class VARCHAR(100),
    ADD COLUMN IF NOT EXISTS max_daily_dose_mg NUMERIC(10, 2);

CREATE INDEX IF NOT EXISTS idx_pharmacy_medications_drug_class
    ON pharmacy.medications (drug_class) WHERE drug_class IS NOT NULL;

ALTER TABLE clinical.allergies
    ADD COLUMN IF NOT EXISTS drug_class VARCHAR(100);

CREATE INDEX IF NOT EXISTS idx_clinical_allergies_drug_class
    ON clinical.allergies (patient_id, drug_class) WHERE status = 'active' AND drug_class IS NOT NULL;

-- Update existing seeded medications with standardized drug classes and max daily doses
UPDATE pharmacy.medications SET drug_class = 'statin', atc_code = 'C10AA05', max_daily_dose_mg = 80.0 WHERE generic_name ILIKE '%Atorvastatin%';
UPDATE pharmacy.medications SET drug_class = 'biguanide', atc_code = 'A10BA02', max_daily_dose_mg = 2000.0 WHERE generic_name ILIKE '%Metformin%';
UPDATE pharmacy.medications SET drug_class = 'analgesic_antipyretic', atc_code = 'N02BE01', max_daily_dose_mg = 4000.0 WHERE generic_name ILIKE '%Paracetamol%' OR generic_name ILIKE '%Acetaminophen%';
UPDATE pharmacy.medications SET drug_class = 'beta_lactam_penicillin', atc_code = 'J01CA04', max_daily_dose_mg = 3000.0 WHERE generic_name ILIKE '%Amoxicillin%';

UPDATE clinical.allergies SET drug_class = 'beta_lactam_penicillin' WHERE allergen ILIKE '%Penicillin%' OR allergen ILIKE '%Amoxicillin%';

-- -----------------------------------------------------------------------------
-- 3. DETERMINISTIC DRUG-DISEASE & DRUG-LAB CONTRAINDICATION RULES
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS pharmacy.drug_contraindications (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    medication_id UUID REFERENCES pharmacy.medications(id) ON DELETE CASCADE,
    drug_class VARCHAR(100),
    rule_type VARCHAR(30) NOT NULL, -- 'diagnosis_icd10', 'lab_threshold', 'renal_hepatic'
    icd10_prefix VARCHAR(20),       -- e.g. 'A90' for Dengue fever
    lab_test_code VARCHAR(50),      -- e.g. 'PLT' (Platelets), 'CREAT' (Creatinine), 'ALT' (SGPT)
    operator VARCHAR(10),           -- '<', '<=', '>', '>='
    threshold_value NUMERIC(12, 4),
    threshold_unit VARCHAR(50),
    severity VARCHAR(30) NOT NULL DEFAULT 'contraindicated',
    clinical_rationale TEXT NOT NULL,
    management_recommendation TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_contraindication_target
        CHECK (medication_id IS NOT NULL OR drug_class IS NOT NULL),
    CONSTRAINT chk_contraindication_rule_type
        CHECK (rule_type IN ('diagnosis_icd10', 'lab_threshold', 'renal_hepatic')),
    CONSTRAINT chk_contraindication_operator
        CHECK (operator IS NULL OR operator IN ('<', '<=', '>', '>=', '=')),
    CONSTRAINT chk_contraindication_severity
        CHECK (severity IN ('moderate', 'severe', 'contraindicated'))
);

CREATE INDEX IF NOT EXISTS idx_drug_contraindications_class
    ON pharmacy.drug_contraindications (drug_class) WHERE is_active = TRUE;

-- Seed critical deterministic drug-disease and drug-lab contraindications
INSERT INTO pharmacy.drug_contraindications (
    id, drug_class, rule_type, icd10_prefix, lab_test_code, operator, threshold_value, threshold_unit, severity, clinical_rationale, management_recommendation
) VALUES
    ('df010101-0000-4000-8000-000000000001', 'nsaid', 'diagnosis_icd10', 'A90', NULL, NULL, NULL, NULL, 'contraindicated',
     'NSAIDs (Ibuprofen, Diclofenac, Aspirin) inhibit platelet aggregation and cause severe gastrointestinal hemorrhage in Dengue Fever.',
     'Use Paracetamol (Acetaminophen) <= 2000-3000 mg/day for antipyresis and maintain oral/IV hydration.'),
    ('df010101-0000-4000-8000-000000000002', 'nsaid', 'lab_threshold', NULL, 'PLT', '<', 100000.0, '/uL', 'contraindicated',
     'NSAIDs are strictly contraindicated in thrombocytopenia (Platelet count < 100,000 /uL) due to acute mucosal and internal bleeding risk.',
     'Withhold all NSAIDs and antiplatelet agents; monitor platelet counts every 12-24 hours.'),
    ('df010101-0000-4000-8000-000000000003', 'biguanide', 'lab_threshold', NULL, 'CREAT', '>', 1.5, 'mg/dL', 'contraindicated',
     'Metformin accumulation in renal impairment (Serum Creatinine > 1.5 mg/dL or eGFR < 30 mL/min) precipitates fatal lactic acidosis.',
     'Discontinue Metformin immediately; consider renal-safe glycemic alternatives.'),
    ('df010101-0000-4000-8000-000000000004', 'statin', 'lab_threshold', NULL, 'ALT', '>', 120.0, 'U/L', 'severe',
     'Active hepatic transaminitis (ALT/SGPT > 3x ULN / > 120 U/L) increases risk of statin-induced hepatotoxicity.',
     'Defer statin initiation or reduce dose until acute hepatic elevation resolves.')
ON CONFLICT (id) DO NOTHING;

-- Table to record explicit physician safety overrides when committing prescriptions
CREATE TABLE IF NOT EXISTS clinical.prescription_safety_overrides (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    prescription_id UUID NOT NULL REFERENCES clinical.prescriptions(id) ON DELETE RESTRICT,
    doctor_id UUID NOT NULL REFERENCES hospital.doctors(id) ON DELETE RESTRICT,
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE RESTRICT,
    alert_type VARCHAR(50) NOT NULL, -- 'drug_allergy', 'drug_class_allergy', 'drug_drug', 'drug_lab_contraindication', 'max_dose'
    severity VARCHAR(30) NOT NULL,
    override_reason TEXT NOT NULL CHECK (char_length(trim(override_reason)) >= 20),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- -----------------------------------------------------------------------------
-- 4. DETERMINISTIC EMERGENCY & TRIAGE ESCALATION QUEUE
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS clinical.triage_escalations (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE RESTRICT,
    chat_session_id UUID REFERENCES ai.chat_sessions(id) ON DELETE SET NULL,
    triggered_by_rule VARCHAR(150) NOT NULL, -- e.g. 'RED_FLAG_SYMPTOM:chest_pain', 'NEWS2_HIGH_RISK:7'
    urgency_level VARCHAR(30) NOT NULL CHECK (urgency_level IN ('URGENT', 'EMERGENCY')),
    assigned_department_id UUID REFERENCES hospital.departments(id) ON DELETE SET NULL,
    acknowledged_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    acknowledged_at TIMESTAMPTZ,
    status VARCHAR(30) NOT NULL DEFAULT 'unacknowledged' CHECK (status IN ('unacknowledged', 'acknowledged', 'resolved')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_triage_escalations_unack
    ON clinical.triage_escalations (status, created_at DESC) WHERE status = 'unacknowledged';

-- -----------------------------------------------------------------------------
-- 5. IMMUTABLE AUDIT LOGS (AI + CLINICAL EHR ACCESS & MUTATION LOGS)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ai.clinical_security_audit_logs (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    actor_user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE RESTRICT,
    actor_role VARCHAR(50) NOT NULL,
    patient_id UUID REFERENCES clinical.patients(id) ON DELETE RESTRICT,
    action_category VARCHAR(50) NOT NULL, -- 'EHR_READ', 'BREAK_GLASS_READ', 'DIAGNOSIS_SIGN_OFF', 'RX_COMMIT', 'RX_OVERRIDE'
    resource_table VARCHAR(100) NOT NULL,
    resource_id UUID,
    justification TEXT,
    ip_address VARCHAR(45),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_clinical_sec_audit_patient
    ON ai.clinical_security_audit_logs (patient_id, created_at DESC);

-- Trigger function enforcing append-only immutability on audit tables
CREATE OR REPLACE FUNCTION public.prevent_audit_log_mutation()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'Audit logs in table %.% are append-only and immutable. UPDATE and DELETE operations are strictly prohibited.', TG_TABLE_SCHEMA, TG_TABLE_NAME;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_immutable_ai_audit_logs ON ai.ai_audit_logs;
CREATE TRIGGER trg_immutable_ai_audit_logs
    BEFORE UPDATE OR DELETE ON ai.ai_audit_logs
    FOR EACH ROW
    EXECUTE FUNCTION public.prevent_audit_log_mutation();

DROP TRIGGER IF EXISTS trg_immutable_clinical_security_audit_logs ON ai.clinical_security_audit_logs;
CREATE TRIGGER trg_immutable_clinical_security_audit_logs
    BEFORE UPDATE OR DELETE ON ai.clinical_security_audit_logs
    FOR EACH ROW
    EXECUTE FUNCTION public.prevent_audit_log_mutation();

-- -----------------------------------------------------------------------------
-- 6. DPDP ACT 2023 PSEUDONYMIZATION / DE-IDENTIFICATION STORED PROCEDURE
-- -----------------------------------------------------------------------------
-- Preserves ON DELETE RESTRICT clinical integrity (NMC statutory medical record retention)
-- while scrubbing personally identifiable information upon verified erasure request.
CREATE OR REPLACE FUNCTION clinical.pseudonymize_patient_pii(target_patient_id UUID, actor_id UUID)
RETURNS VOID AS $$
DECLARE
    target_user_id UUID;
BEGIN
    SELECT user_id INTO target_user_id FROM clinical.patients WHERE id = target_patient_id;
    IF target_user_id IS NULL THEN
        RAISE EXCEPTION 'Patient % not found', target_patient_id;
    END IF;

    UPDATE auth.users
    SET email = 'redacted-' || target_user_id::text || '@pseudonymized.invalid',
        first_name = 'REDACTED',
        last_name = 'PATIENT',
        is_active = FALSE
    WHERE id = target_user_id;

    UPDATE clinical.patients
    SET phone = NULL,
        address = 'REDACTED_PER_DPDP_ERASURE',
        emergency_contact_name = NULL,
        emergency_contact_phone = NULL
    WHERE id = target_patient_id;

    INSERT INTO ai.clinical_security_audit_logs (
        actor_user_id, actor_role, patient_id, action_category, resource_table, resource_id, justification
    ) VALUES (
        actor_id, 'ADMIN', target_patient_id, 'DPDP_PII_PSEUDONYMIZATION', 'clinical.patients', target_patient_id,
        'PII scrubbed under DPDP Act erasure workflow while retaining anonymized clinical encounter rows.'
    );
END;
$$ LANGUAGE plpgsql;

COMMIT;

