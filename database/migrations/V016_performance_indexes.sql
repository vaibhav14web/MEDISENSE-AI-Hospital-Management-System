-- =============================================================================
-- Migration: V016_performance_indexes.sql
-- Description: Performance and composite indexes for AI-HMS with rationale
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

-- -----------------------------------------------------------------------------
-- 1. HOSPITAL SCHEMA INDEXES
-- -----------------------------------------------------------------------------

-- Doctors by department: Accelerates directory lookups, department doctor rosters,
-- and appointment scheduling filters.
CREATE INDEX IF NOT EXISTS idx_doctors_department_id 
    ON hospital.doctors (department_id);

-- Appointments by patient and time: Accelerates patient portal appointment history,
-- upcoming appointment checks, and timeline generation.
CREATE INDEX IF NOT EXISTS idx_appointments_patient_scheduled 
    ON hospital.appointments (patient_id, scheduled_at DESC);

-- Appointments by doctor and time: Essential for rendering the doctor's daily/weekly
-- calendar, shift management, and slot availability checks.
CREATE INDEX IF NOT EXISTS idx_appointments_doctor_scheduled 
    ON hospital.appointments (doctor_id, scheduled_at);

-- Appointments by status: Efficiently filters cancelled or pending appointments in
-- hospital operations dashboards without full-table scans.
CREATE INDEX IF NOT EXISTS idx_appointments_status 
    ON hospital.appointments (status);

-- -----------------------------------------------------------------------------
-- 2. CLINICAL SCHEMA INDEXES
-- -----------------------------------------------------------------------------

-- Medical records (encounters) by patient and visit date: Core clinical query pattern
-- for loading a patient's longitudinal Electronic Health Record (EHR).
CREATE INDEX IF NOT EXISTS idx_medical_records_patient_visit 
    ON clinical.medical_records (patient_id, visit_date DESC);

-- Medical records by doctor: Supports provider productivity dashboards and audit trails
-- of encounters documented by an attending physician.
CREATE INDEX IF NOT EXISTS idx_medical_records_doctor_id 
    ON clinical.medical_records (doctor_id);

-- Medical records by appointment: Enables instant foreign key navigation from an appointment
-- directly to the encounter note.
CREATE INDEX IF NOT EXISTS idx_medical_records_appointment_id 
    ON clinical.medical_records (appointment_id);

-- Vitals by patient and recording timestamp: Used by vitals trending charts, early warning
-- score calculations (NEWS/MEWS), and ML feature extraction.
CREATE INDEX IF NOT EXISTS idx_vitals_patient_recorded 
    ON clinical.vitals (patient_id, recorded_at DESC);

-- Vitals by encounter/medical record: Joins vitals to the specific encounter during clinical reviews.
CREATE INDEX IF NOT EXISTS idx_vitals_medical_record_id 
    ON clinical.vitals (medical_record_id);

-- Lab results by patient and test execution time: Essential for longitudinal lab panels,
-- patient portals, and automated risk scoring engines.
CREATE INDEX IF NOT EXISTS idx_lab_results_patient_performed 
    ON clinical.lab_results (patient_id, performed_at DESC);

-- Lab results by test name and code: Speeds up targeted queries for specific biomarkers
-- (e.g. Glucose, HbA1c, Creatinine) when computing ML features across cohorts.
CREATE INDEX IF NOT EXISTS idx_lab_results_test_lookup 
    ON clinical.lab_results (test_name, test_code);

-- Lab results abnormal flag: Enables quick triage dashboards for urgent clinical review
-- of critical lab values.
CREATE INDEX IF NOT EXISTS idx_lab_results_abnormal 
    ON clinical.lab_results (patient_id, abnormal_flag) 
    WHERE abnormal_flag = TRUE;

-- Diagnoses by patient and diagnosis date: Powers patient problem lists, chronic disease
-- registries, and risk-adjustment calculations.
CREATE INDEX IF NOT EXISTS idx_diagnoses_patient_diagnosed 
    ON clinical.diagnoses (patient_id, diagnosed_at DESC);

-- Diagnoses by code: Accelerates epidemiological reporting and cohort identification
-- (e.g. all patients diagnosed with ICD-10 'E11' Type 2 Diabetes).
CREATE INDEX IF NOT EXISTS idx_diagnoses_code 
    ON clinical.diagnoses (diagnosis_code);

-- Diagnoses by status: Quickly fetches currently active conditions for clinical decision support.
CREATE INDEX IF NOT EXISTS idx_diagnoses_active 
    ON clinical.diagnoses (patient_id, status) 
    WHERE status = 'active';

-- Symptoms by patient and recorded time: Facilitates symptom progression tracking
-- and diagnostic differential reasoning in clinical workflows.
CREATE INDEX IF NOT EXISTS idx_symptoms_patient_recorded 
    ON clinical.symptoms (patient_id, recorded_at DESC);

-- Prescriptions by patient and status: Critical for medication reconciliation and
-- real-time drug-drug interaction screening against active regimens.
CREATE INDEX IF NOT EXISTS idx_prescriptions_patient_status 
    ON clinical.prescriptions (patient_id, status);

-- Prescriptions by prescribing doctor: Supports physician order tracking and prescribing audits.
CREATE INDEX IF NOT EXISTS idx_prescriptions_doctor_id 
    ON clinical.prescriptions (doctor_id);

-- Prescriptions by medication: Tracks formulary utilization and drug recall notifications.
CREATE INDEX IF NOT EXISTS idx_prescriptions_medication_id 
    ON clinical.prescriptions (medication_id);

-- -----------------------------------------------------------------------------
-- 3. PHARMACY SCHEMA INDEXES
-- -----------------------------------------------------------------------------

-- Medication search: Supports auto-completion and formulary lookups by generic or brand name.
CREATE INDEX IF NOT EXISTS idx_medications_generic_name 
    ON pharmacy.medications (generic_name);
CREATE INDEX IF NOT EXISTS idx_medications_brand_name 
    ON pharmacy.medications (brand_name);

-- Inventory by medication and expiry date: Crucial for First-Expired, First-Out (FEFO)
-- dispensing and stock replenishment alerts.
CREATE INDEX IF NOT EXISTS idx_inventory_medication_expiry 
    ON pharmacy.medication_inventory (medication_id, expiry_date);

-- Inventory reorder threshold alerts: Partial index targeting low stock items.
CREATE INDEX IF NOT EXISTS idx_inventory_reorder 
    ON pharmacy.medication_inventory (medication_id, quantity) 
    WHERE quantity <= reorder_threshold;

-- -----------------------------------------------------------------------------
-- 4. IMAGING SCHEMA INDEXES
-- -----------------------------------------------------------------------------

-- Medical images by patient and study date: Optimizes imaging history display for radiology
-- review and PACS/Viewer integrations.
CREATE INDEX IF NOT EXISTS idx_images_patient_study 
    ON imaging.medical_images (patient_id, study_date DESC);

-- Medical images by modality and body part: Filters imaging studies for computer-vision
-- model inference pipelines (e.g. Chest X-Rays).
CREATE INDEX IF NOT EXISTS idx_images_modality_body_part 
    ON imaging.medical_images (modality, body_part);

-- -----------------------------------------------------------------------------
-- 5. AI SCHEMA INDEXES
-- -----------------------------------------------------------------------------

-- Model versions by name and status: Fast lookup for active models during inference routing.
CREATE INDEX IF NOT EXISTS idx_ai_models_name_status 
    ON ai.ai_model_versions (model_name, status);

-- Predictions by patient and timestamp: Fast retrieval of historical AI scores and risk trends.
CREATE INDEX IF NOT EXISTS idx_ai_predictions_patient_created 
    ON ai.ai_predictions (patient_id, created_at DESC);

-- Predictions by model version: Auditing, validation, drift detection, and cohort analytics
-- for specific model versions.
CREATE INDEX IF NOT EXISTS idx_ai_predictions_model_version 
    ON ai.ai_predictions (model_version_id, created_at DESC);

-- Unreviewed predictions: Assists clinician worklists for evaluating unverified AI inferences.
CREATE INDEX IF NOT EXISTS idx_ai_predictions_unreviewed 
    ON ai.ai_predictions (patient_id, is_reviewed_by_clinician) 
    WHERE is_reviewed_by_clinician = FALSE;

-- AI audit logs by patient: Regulatory compliance and privacy auditing (HIPAA/GDPR)
-- when tracking which systems accessed patient data.
CREATE INDEX IF NOT EXISTS idx_ai_audit_patient_created 
    ON ai.ai_audit_logs (patient_id, created_at DESC);

-- AI audit logs by timestamp: General operational monitoring, latency tracking, and error rate metrics.
CREATE INDEX IF NOT EXISTS idx_ai_audit_created 
    ON ai.ai_audit_logs (created_at DESC);

COMMIT;
