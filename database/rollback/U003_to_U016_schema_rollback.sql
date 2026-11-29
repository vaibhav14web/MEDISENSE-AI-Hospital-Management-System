-- =============================================================================
-- Rollback: U003_to_U016_schema_rollback.sql
-- Description: Reversible teardown of tables created by migrations V003 through V016
-- CAUTION: Drops newly added tables in reverse dependency order.
-- DOES NOT TOUCH auth.roles, auth.users, hospital.departments, hospital.doctors, clinical.patients.
-- =============================================================================

BEGIN;

-- 0. Synopsis gap extension objects
DROP TABLE IF EXISTS ai.chat_messages CASCADE;
DROP TABLE IF EXISTS ai.chat_sessions CASCADE;
DROP TABLE IF EXISTS clinical.dictations CASCADE;
DROP TABLE IF EXISTS clinical.allergies CASCADE;
DROP TABLE IF EXISTS pharmacy.drug_interactions CASCADE;
DROP TABLE IF EXISTS clinical.symptom_catalog CASCADE;
DROP TABLE IF EXISTS hospital.doctor_availability CASCADE;

-- 1. AI schema objects
DROP TABLE IF EXISTS ai.ai_audit_logs CASCADE;
DROP TABLE IF EXISTS ai.ai_predictions CASCADE;
DROP TABLE IF EXISTS ai.ai_model_versions CASCADE;

-- 2. Imaging schema objects
DROP TABLE IF EXISTS imaging.medical_images CASCADE;

-- 3. Pharmacy schema objects
DROP TABLE IF EXISTS clinical.prescriptions CASCADE;
DROP TABLE IF EXISTS pharmacy.medication_inventory CASCADE;
DROP TABLE IF EXISTS pharmacy.medications CASCADE;

-- 4. Clinical schema objects
DROP TABLE IF EXISTS clinical.symptoms CASCADE;
DROP TABLE IF EXISTS clinical.diagnoses CASCADE;
DROP TABLE IF EXISTS clinical.lab_results CASCADE;
DROP TABLE IF EXISTS clinical.vitals CASCADE;
DROP TABLE IF EXISTS clinical.medical_records CASCADE;

-- 5. Hospital appointments
DROP TABLE IF EXISTS hospital.appointments CASCADE;

COMMIT;
