-- =============================================================================
-- Rollback: U025_seed_synthea_cohort.sql
-- Description: Cleans up Synthea-imported cohort data while preserving demo records
-- =============================================================================

BEGIN;

-- Delete records referencing Synthea patients (identified by example.org emails)
DELETE FROM clinical.lab_results 
WHERE patient_id IN (
    SELECT p.id FROM clinical.patients p 
    JOIN auth.users u ON p.user_id = u.id 
    WHERE u.email LIKE '%@example.org'
);

DELETE FROM clinical.vitals 
WHERE patient_id IN (
    SELECT p.id FROM clinical.patients p 
    JOIN auth.users u ON p.user_id = u.id 
    WHERE u.email LIKE '%@example.org'
);

DELETE FROM clinical.allergies 
WHERE patient_id IN (
    SELECT p.id FROM clinical.patients p 
    JOIN auth.users u ON p.user_id = u.id 
    WHERE u.email LIKE '%@example.org'
);

DELETE FROM clinical.prescriptions 
WHERE patient_id IN (
    SELECT p.id FROM clinical.patients p 
    JOIN auth.users u ON p.user_id = u.id 
    WHERE u.email LIKE '%@example.org'
);

DELETE FROM clinical.diagnoses 
WHERE patient_id IN (
    SELECT p.id FROM clinical.patients p 
    JOIN auth.users u ON p.user_id = u.id 
    WHERE u.email LIKE '%@example.org'
);

DELETE FROM clinical.medical_records 
WHERE patient_id IN (
    SELECT p.id FROM clinical.patients p 
    JOIN auth.users u ON p.user_id = u.id 
    WHERE u.email LIKE '%@example.org'
);

DELETE FROM hospital.appointments 
WHERE patient_id IN (
    SELECT p.id FROM clinical.patients p 
    JOIN auth.users u ON p.user_id = u.id 
    WHERE u.email LIKE '%@example.org'
);

DELETE FROM clinical.patients 
WHERE user_id IN (
    SELECT id FROM auth.users WHERE email LIKE '%@example.org'
);

DELETE FROM auth.users 
WHERE email LIKE '%@example.org';

COMMIT;
