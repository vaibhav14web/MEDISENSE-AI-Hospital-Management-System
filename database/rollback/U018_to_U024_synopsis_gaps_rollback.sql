-- =============================================================================
-- Rollback: U018_to_U024_synopsis_gaps_rollback.sql
-- Description: Reversible teardown of tables and objects added by migrations
--              V018 through V024 (synopsis gap extensions)
-- CAUTION: Drops objects in reverse dependency order.
-- =============================================================================

BEGIN;

-- 1. AI Chatbot
DROP TABLE IF EXISTS ai.chat_messages CASCADE;
DROP TABLE IF EXISTS ai.chat_sessions CASCADE;

-- 2. Voice Prescriptions Dictations
DROP TABLE IF EXISTS clinical.dictations CASCADE;

-- 3. Pharmacy Interactions & Clinical Allergies
DROP TABLE IF EXISTS clinical.allergies CASCADE;
DROP TABLE IF EXISTS pharmacy.drug_interactions CASCADE;

-- 4. Clinical Symptom Catalog & Foreign Key
ALTER TABLE clinical.symptoms DROP COLUMN IF EXISTS symptom_catalog_id CASCADE;
DROP TABLE IF EXISTS clinical.symptom_catalog CASCADE;

-- 5. Doctor Availability & Appointment Times
DROP TABLE IF EXISTS hospital.doctor_availability CASCADE;
ALTER TABLE hospital.appointments DROP CONSTRAINT IF EXISTS chk_appointment_actual_times CASCADE;
ALTER TABLE hospital.appointments DROP COLUMN IF EXISTS started_at CASCADE;
ALTER TABLE hospital.appointments DROP COLUMN IF EXISTS ended_at CASCADE;

COMMIT;
