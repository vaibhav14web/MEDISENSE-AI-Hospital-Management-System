-- =============================================================================
-- Migration: V023_performance_indexes_synopsis_gaps.sql
-- Description: Composite and foreign-key performance indexes for new synopsis tables
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

-- 1. Indexes for hospital.doctor_availability
CREATE INDEX IF NOT EXISTS idx_doctor_availability_doc_day 
    ON hospital.doctor_availability (doctor_id, day_of_week) 
    WHERE is_active = TRUE;

-- 2. Indexes for hospital.appointments actual duration
CREATE INDEX IF NOT EXISTS idx_appointments_started_ended 
    ON hospital.appointments (doctor_id, started_at DESC) 
    WHERE started_at IS NOT NULL;

-- 3. Indexes for clinical.symptom_catalog & clinical.symptoms FK
CREATE INDEX IF NOT EXISTS idx_symptom_catalog_code 
    ON clinical.symptom_catalog (symptom_code);

CREATE INDEX IF NOT EXISTS idx_symptoms_catalog_id 
    ON clinical.symptoms (symptom_catalog_id);

-- 4. Indexes for pharmacy.drug_interactions
CREATE INDEX IF NOT EXISTS idx_drug_interactions_pair 
    ON pharmacy.drug_interactions (drug_a, drug_b);

CREATE INDEX IF NOT EXISTS idx_drug_interactions_drug_b 
    ON pharmacy.drug_interactions (drug_b);

-- 5. Indexes for clinical.allergies
CREATE INDEX IF NOT EXISTS idx_allergies_patient_status 
    ON clinical.allergies (patient_id, status);

CREATE INDEX IF NOT EXISTS idx_allergies_medication 
    ON clinical.allergies (medication_id) 
    WHERE medication_id IS NOT NULL;

-- 6. Indexes for clinical.dictations
CREATE INDEX IF NOT EXISTS idx_dictations_prescription 
    ON clinical.dictations (prescription_id);

CREATE INDEX IF NOT EXISTS idx_dictations_doctor 
    ON clinical.dictations (doctor_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_dictations_patient 
    ON clinical.dictations (patient_id, created_at DESC);

-- 7. Indexes for ai.chat_sessions & ai.chat_messages
CREATE INDEX IF NOT EXISTS idx_chat_sessions_user 
    ON ai.chat_sessions (user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_patient 
    ON ai.chat_sessions (patient_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_chat_messages_session 
    ON ai.chat_messages (session_id, created_at ASC);

CREATE INDEX IF NOT EXISTS idx_chat_messages_handed_off 
    ON ai.chat_messages (session_id, handed_off) 
    WHERE handed_off = TRUE;

COMMIT;
