-- =============================================================================
-- Migration: V017_seed_demo_data.sql
-- Description: Safe synthetic demo seed data for AI-HMS development & testing
-- Engine: PostgreSQL 18
-- NOTE: ALL DATA IN THIS FILE IS SYNTHETIC FOR TESTING AND DEMONSTRATION PURPOSES.
-- =============================================================================

BEGIN;

-- -----------------------------------------------------------------------------
-- 1. AUTH ROLES (Preserve existing or populate baseline)
-- -----------------------------------------------------------------------------
INSERT INTO auth.roles (id, name, description)
VALUES
    ('e27b7e09-3f0d-4f37-b68d-50aa40e78c04', 'ADMIN', 'System administrator'),
    ('a1a821c3-b03f-4af6-a742-b350688d3c6c', 'DOCTOR', 'Medical doctor'),
    ('19419f1e-581b-476d-8631-79a9e5a6eda4', 'NURSE', 'Nursing staff'),
    ('0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', 'PATIENT', 'Patient user')
ON CONFLICT (name) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 2. AUTH USERS (Preserve existing doctor/patient; add additional demo users)
-- -----------------------------------------------------------------------------
-- Existing Dr. Rahul Sharma: 723ae11e-b193-45f9-91e4-c873bc488624
-- Existing Patient Amit Kumar: 6b39e391-ca4b-4e81-9157-1bafc2052d84
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES
    ('723ae11e-b193-45f9-91e4-c873bc488624', 'doctor@example.com', '$2a$12$synthetic_hash_demo_doctor_cardio', 'Rahul', 'Sharma', 'a1a821c3-b03f-4af6-a742-b350688d3c6c', TRUE),
    ('6b39e391-ca4b-4e81-9157-1bafc2052d84', 'patient@example.com', '$2a$12$synthetic_hash_demo_patient_amit', 'Amit', 'Kumar', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE),
    ('3a2c6d4e-5f1a-4b7c-8e9d-0a1b2c3d4e5f', 'doctor.patel@example.com', '$2a$12$synthetic_hash_demo_dr_priya', 'Priya', 'Patel', 'a1a821c3-b03f-4af6-a742-b350688d3c6c', TRUE),
    ('4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a', 'nurse.ananya@example.com', '$2a$12$synthetic_hash_demo_nurse_ananya', 'Ananya', 'Deshmukh', '19419f1e-581b-476d-8631-79a9e5a6eda4', TRUE),
    ('5c4e8f6a-7b3c-4d9e-0a1f-2c3d4e5f6a7b', 'patient.sunita@example.com', '$2a$12$synthetic_hash_demo_patient_sunita', 'Sunita', 'Rao', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (email) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 3. HOSPITAL DEPARTMENTS (Preserve existing)
-- -----------------------------------------------------------------------------
INSERT INTO hospital.departments (id, name, description)
VALUES
    ('6ee77e4e-4edc-421e-9a9d-4782bbba3ae0', 'General Medicine', 'General medical care'),
    ('fb6b5eed-06d7-4198-ab3f-9601fa25ccbd', 'Cardiology', 'Heart and cardiovascular care'),
    ('7aef793b-bef7-4e26-b0ed-3af1746c38f7', 'Neurology', 'Neurological care'),
    ('e67b81b6-76f0-4413-a1d8-808455393526', 'Orthopedics', 'Musculoskeletal care'),
    ('5793be2d-89f2-48a9-8526-115b29165743', 'Radiology', 'Medical imaging and diagnostics'),
    ('73ca739c-24bd-470f-ba90-8bee2bfb54aa', 'Emergency', 'Emergency medical services')
ON CONFLICT (name) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 4. HOSPITAL DOCTORS
-- -----------------------------------------------------------------------------
-- Link Dr. Rahul Sharma to Cardiology and Dr. Priya Patel to Neurology
INSERT INTO hospital.doctors (id, user_id, department_id, license_number, specialization)
VALUES
    ('ed010101-0000-4000-8000-000000000001', '723ae11e-b193-45f9-91e4-c873bc488624', 'fb6b5eed-06d7-4198-ab3f-9601fa25ccbd', 'MCI-CARDIO-88219', 'Interventional Cardiology'),
    ('ed020202-0000-4000-8000-000000000002', '3a2c6d4e-5f1a-4b7c-8e9d-0a1b2c3d4e5f', '7aef793b-bef7-4e26-b0ed-3af1746c38f7', 'MCI-NEURO-94032', 'Cognitive Neurology')
ON CONFLICT (user_id) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 5. CLINICAL PATIENTS (Preserve Amit Kumar; add Sunita Rao)
-- -----------------------------------------------------------------------------
-- Existing Amit Kumar: bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES
    ('bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', '6b39e391-ca4b-4e81-9157-1bafc2052d84', '2002-05-14', 'Male', 'O+', '9999999999', 'Demo Address 42, Green Park, New Delhi', 'Demo Contact', '8888888888'),
    ('ee020202-0000-4000-8000-000000000002', '5c4e8f6a-7b3c-4d9e-0a1f-2c3d4e5f6a7b', '1985-11-20', 'Female', 'B+', '9888877777', 'Sector 15, Vashi, Navi Mumbai', 'Ramesh Rao', '9777766666')
ON CONFLICT (user_id) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 6. HOSPITAL APPOINTMENTS
-- -----------------------------------------------------------------------------
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, status, reason, notes)
VALUES
    ('ba010101-0000-4000-8000-000000000001', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'ed010101-0000-4000-8000-000000000001', '2026-09-10 10:00:00+05:30', 'completed', 'Routine cardiovascular screening and fatigue check', 'Patient reported mild chest tightness on exertion.'),
    ('ba010101-0000-4000-8000-000000000002', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'ed010101-0000-4000-8000-000000000001', '2026-09-25 11:30:00+05:30', 'scheduled', 'Follow-up on lipid panel & lifestyle modification', 'Review repeat fasting lipid profile and tolerability of Atorvastatin.'),
    ('ba010101-0000-4000-8000-000000000003', 'ee020202-0000-4000-8000-000000000002', 'ed020202-0000-4000-8000-000000000002', '2026-09-22 14:00:00+05:30', 'scheduled', 'Recurrent migraine evaluation', 'Referred from General Medicine.')
ON CONFLICT (id) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 7. CLINICAL MEDICAL RECORDS (ENCOUNTERS)
-- -----------------------------------------------------------------------------
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES
    ('bc010101-0000-4000-8000-000000000001', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'ed010101-0000-4000-8000-000000000001', 'ba010101-0000-4000-8000-000000000001', '2026-09-10 10:15:00+05:30',
     'Mild chest tightness on exertion and generalized fatigue over 2 weeks',
     'Patient is a 24-year-old male presenting with intermittent non-radiating chest discomfort during vigorous jogging. No syncope or palpitations. S1, S2 normal, no murmurs. Lungs clear to auscultation. Ordered comprehensive metabolic panel, fasting lipid panel, ECG, and Chest X-Ray.',
     '1. Initiate Atorvastatin 10mg PO once daily at bedtime. 2. Dietary counselling: low saturated fat Mediterranean-style diet. 3. Return for follow-up in 2 weeks with repeat lipid profile.',
     'finalized')
ON CONFLICT (id) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 8. CLINICAL VITALS
-- -----------------------------------------------------------------------------
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES
    ('be010101-0000-4000-8000-000000000001', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'bc010101-0000-4000-8000-000000000001', 36.8, 74, 16, 128, 82, 98.5, 78.50, 175.00, '2026-09-10 10:05:00+05:30', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 9. CLINICAL LAB RESULTS
-- -----------------------------------------------------------------------------
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, reference_range, abnormal_flag, status, performed_at)
VALUES
    ('bf010101-0000-4000-8000-000000000001', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'bc010101-0000-4000-8000-000000000001', 'Fasting Blood Glucose', '1558-6', '95.0', 95.0, 'mg/dL', '70 - 99 mg/dL', FALSE, 'completed', '2026-09-10 10:45:00+05:30'),
    ('bf010101-0000-4000-8000-000000000002', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'bc010101-0000-4000-8000-000000000001', 'Hemoglobin A1c', '4548-4', '5.6', 5.6, '%', '< 5.7 %', FALSE, 'completed', '2026-09-10 10:45:00+05:30'),
    ('bf010101-0000-4000-8000-000000000003', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'bc010101-0000-4000-8000-000000000001', 'Serum Creatinine', '2160-0', '0.95', 0.95, 'mg/dL', '0.70 - 1.30 mg/dL', FALSE, 'completed', '2026-09-10 10:45:00+05:30'),
    ('bf010101-0000-4000-8000-000000000004', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'bc010101-0000-4000-8000-000000000001', 'Total Cholesterol', '2093-3', '215.0', 215.0, 'mg/dL', '< 200 mg/dL', TRUE, 'completed', '2026-09-10 10:45:00+05:30'),
    ('bf010101-0000-4000-8000-000000000005', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'bc010101-0000-4000-8000-000000000001', 'LDL Cholesterol', '13457-7', '138.0', 138.0, 'mg/dL', '< 100 mg/dL', TRUE, 'completed', '2026-09-10 10:45:00+05:30'),
    ('bf010101-0000-4000-8000-000000000006', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'bc010101-0000-4000-8000-000000000001', 'HDL Cholesterol', '2085-9', '48.0', 48.0, 'mg/dL', '> 40 mg/dL', FALSE, 'completed', '2026-09-10 10:45:00+05:30'),
    ('bf010101-0000-4000-8000-000000000007', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'bc010101-0000-4000-8000-000000000001', 'Triglycerides', '2571-8', '162.0', 162.0, 'mg/dL', '< 150 mg/dL', TRUE, 'completed', '2026-09-10 10:45:00+05:30'),
    ('bf010101-0000-4000-8000-000000000008', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'bc010101-0000-4000-8000-000000000001', 'Hemoglobin', '718-7', '14.8', 14.8, 'g/dL', '13.8 - 17.2 g/dL', FALSE, 'completed', '2026-09-10 10:45:00+05:30'),
    ('bf010101-0000-4000-8000-000000000009', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'bc010101-0000-4000-8000-000000000001', 'White Blood Cell Count', '6690-2', '6.8', 6.8, '10*3/uL', '4.5 - 11.0 10*3/uL', FALSE, 'completed', '2026-09-10 10:45:00+05:30')
ON CONFLICT (id) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 10. CLINICAL DIAGNOSES
-- -----------------------------------------------------------------------------
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, description, status, diagnosed_at, diagnosed_by)
VALUES
    ('da010101-0000-4000-8000-000000000001', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'bc010101-0000-4000-8000-000000000001', 'E78.5', 'ICD-10', 'Hyperlipidemia, unspecified', 'Elevated total cholesterol (215 mg/dL) and LDL (138 mg/dL)', 'active', '2026-09-10 11:00:00+05:30', 'ed010101-0000-4000-8000-000000000001'),
    ('da010101-0000-4000-8000-000000000002', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'bc010101-0000-4000-8000-000000000001', 'R07.89', 'ICD-10', 'Other chest pain', 'Exertional non-cardiac chest discomfort under evaluation', 'suspected', '2026-09-10 11:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 11. CLINICAL SYMPTOMS
-- -----------------------------------------------------------------------------
INSERT INTO clinical.symptoms (id, patient_id, medical_record_id, symptom_name, description, severity, onset, duration, recorded_at)
VALUES
    ('db010101-0000-4000-8000-000000000001', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'bc010101-0000-4000-8000-000000000001', 'Chest tightness', 'Tight sensation across mid-sternum during jogging', 'moderate', '2026-09-07 08:00:00+05:30', '3 days', '2026-09-10 10:10:00+05:30'),
    ('db010101-0000-4000-8000-000000000002', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'bc010101-0000-4000-8000-000000000001', 'Fatigue', 'General lack of energy during daytime activities', 'mild', '2026-08-27 00:00:00+05:30', '2 weeks', '2026-09-10 10:10:00+05:30')
ON CONFLICT (id) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 12. PHARMACY MEDICATIONS
-- -----------------------------------------------------------------------------
INSERT INTO pharmacy.medications (id, name, generic_name, brand_name, form, strength, manufacturer, description, is_active)
VALUES
    ('dc010101-0000-4000-8000-000000000001', 'Atorvastatin 10mg', 'Atorvastatin Calcium', 'Lipitor', 'Tablet', '10 mg', 'Pfizer Inc.', 'HMG-CoA reductase inhibitor lipid-lowering agent', TRUE),
    ('dc010101-0000-4000-8000-000000000002', 'Metformin 500mg', 'Metformin Hydrochloride', 'Glucophage', 'Tablet', '500 mg', 'Merck Sante', 'Biguanide antidiabetic medication', TRUE),
    ('dc010101-0000-4000-8000-000000000003', 'Paracetamol 500mg', 'Acetaminophen', 'Panadol', 'Tablet', '500 mg', 'GSK Consumer', 'Analgesic and antipyretic medication', TRUE),
    ('dc010101-0000-4000-8000-000000000004', 'Amoxicillin 500mg', 'Amoxicillin Trihydrate', 'Amoxil', 'Capsule', '500 mg', 'Sandoz', 'Beta-lactam antibiotic', TRUE)
ON CONFLICT (id) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 13. PHARMACY MEDICATION INVENTORY
-- -----------------------------------------------------------------------------
INSERT INTO pharmacy.medication_inventory (id, medication_id, batch_number, quantity, unit, expiry_date, received_date, supplier, reorder_threshold)
VALUES
    ('dd010101-0000-4000-8000-000000000001', 'dc010101-0000-4000-8000-000000000001', 'BAT-ATV-2026-A1', 450, 'tablets', '2028-06-30', '2026-06-01', 'Global Pharma Logistics', 100),
    ('dd010101-0000-4000-8000-000000000002', 'dc010101-0000-4000-8000-000000000002', 'BAT-MET-2026-B3', 600, 'tablets', '2028-12-31', '2026-07-15', 'Apex Health Supplies', 150),
    ('dd010101-0000-4000-8000-000000000003', 'dc010101-0000-4000-8000-000000000003', 'BAT-PAR-2026-C8', 1200, 'tablets', '2029-03-31', '2026-08-10', 'Sunrise Med Distribution', 200),
    ('dd010101-0000-4000-8000-000000000004', 'dc010101-0000-4000-8000-000000000004', 'BAT-AMX-2026-D2', 320, 'capsules', '2027-11-30', '2026-05-20', 'Biocare Distribution', 80)
ON CONFLICT (medication_id, batch_number) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 14. CLINICAL PRESCRIPTIONS
-- -----------------------------------------------------------------------------
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, instructions, start_date, end_date, status)
VALUES
    ('de010101-0000-4000-8000-000000000001', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'ed010101-0000-4000-8000-000000000001', 'bc010101-0000-4000-8000-000000000001', 'dc010101-0000-4000-8000-000000000001',
     '10 mg', 'Once daily at bedtime', 'Oral', '30 days', 'Take with water at bedtime. Avoid grapefruit juice.', '2026-09-10', '2026-10-10', 'active')
ON CONFLICT (id) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 15. IMAGING MEDICAL IMAGES
-- -----------------------------------------------------------------------------
INSERT INTO imaging.medical_images (id, patient_id, medical_record_id, image_type, modality, file_uri, file_format, file_size_bytes, body_part, study_date, uploaded_at, uploaded_by, status, metadata)
VALUES
    ('df010101-0000-4000-8000-000000000001', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'bc010101-0000-4000-8000-000000000001',
     'Diagnostic Chest Radiograph', 'X-Ray', 's3://ai-hms-imaging/2026/09/10/cxr_patient_amit_pa.dcm', 'DICOM', 35489000, 'Chest', '2026-09-10 11:15:00+05:30', '2026-09-10 11:30:00+05:30', '723ae11e-b193-45f9-91e4-c873bc488624', 'available',
     '{"view_position": "PA", "photometric_interpretation": "MONOCHROME2", "kvp": 120, "exposure_time_ms": 12, "sop_class_uid": "1.2.840.10008.5.1.4.1.1.1"}'::jsonb)
ON CONFLICT (id) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 16. AI MODEL VERSIONS
-- -----------------------------------------------------------------------------
INSERT INTO ai.ai_model_versions (id, model_name, model_type, version, framework, task, dataset_reference, metrics, artifact_uri, parameters, status)
VALUES
    ('ea010101-0000-4000-8000-000000000001', 'Cardiovascular Risk Predictor', 'Tabular Risk Assessment', 'v1.1.0', 'XGBoost', '10-Year ASCVD Risk Estimation', 'Framingham-Cohort-v3', '{"auroc": 0.884, "accuracy": 0.841, "brier_score": 0.082}'::jsonb, 'models/registry/cardio_risk_xgb_v1.1.0.onnx', '{"n_estimators": 250, "max_depth": 5, "learning_rate": 0.03}'::jsonb, 'active'),
    ('ea010101-0000-4000-8000-000000000002', 'Chest X-Ray Pathology Classifier', 'Computer Vision Classification', 'v2.0.1', 'PyTorch', 'Thoracic Abnormality Detection', 'NIH-ChestXray14-splitB', '{"auroc_pneumonia": 0.925, "auroc_cardiomegaly": 0.941, "mean_auc": 0.912}'::jsonb, 'models/registry/cxr_densenet121_v2.0.1.pt', '{"architecture": "DenseNet121", "input_size": [512, 512], "threshold": 0.50}'::jsonb, 'active'),
    ('ea010101-0000-4000-8000-000000000003', 'Type-2 Diabetes Risk Assessor', 'Tabular Risk Assessment', 'v1.0.0', 'Scikit-Learn', '3-Year Diabetes Onset Risk', 'NHANES-Diabetes-Cohort-2024', '{"auroc": 0.865, "sensitivity": 0.812, "specificity": 0.840}'::jsonb, 'models/registry/diabetes_rf_v1.0.0.joblib', '{"n_estimators": 300, "min_samples_split": 4}'::jsonb, 'active')
ON CONFLICT (model_name, version) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 17. AI PREDICTIONS (Explicitly isolated from clinical diagnoses)
-- -----------------------------------------------------------------------------
INSERT INTO ai.ai_predictions (id, patient_id, model_version_id, medical_record_id, prediction_type, input_reference, prediction, confidence, probability, explanation, is_reviewed_by_clinician, reviewed_by, reviewed_at, review_notes)
VALUES
    ('eb010101-0000-4000-8000-000000000001', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'ea010101-0000-4000-8000-000000000001', 'bc010101-0000-4000-8000-000000000001',
     'Cardiovascular Risk Assessment',
     '{"vitals_id": "be010101-0000-4000-8000-000000000001", "labs": ["bf010101-0000-4000-8000-000000000004", "bf010101-0000-4000-8000-000000000005"], "systolic_bp": 128, "total_cholesterol": 215, "hdl": 48, "age": 24, "gender": "Male"}'::jsonb,
     '{"risk_category": "Borderline-Elevated", "10_year_ascvd_pct": 5.8, "optimal_target_ldl": 100}'::jsonb,
     0.8920, 0.0580,
     '{"top_risk_drivers": [{"feature": "Total Cholesterol", "shap_value": 0.28}, {"feature": "LDL Cholesterol", "shap_value": 0.24}, {"feature": "Age", "shap_value": -0.42}]}'::jsonb,
     TRUE, 'ed010101-0000-4000-8000-000000000001', '2026-09-10 11:35:00+05:30', 'Agrees with borderline risk driven by hyperlipidemia. Initiated low-dose statin therapy.'),
    ('eb010101-0000-4000-8000-000000000002', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'ea010101-0000-4000-8000-000000000002', 'bc010101-0000-4000-8000-000000000001',
     'Thoracic Abnormality Screening',
     '{"image_id": "df010101-0000-4000-8000-000000000001", "modality": "X-Ray", "body_part": "Chest"}'::jsonb,
     '{"cardiomegaly": "Negative", "pneumonia": "Negative", "effusion": "Negative", "overall_finding": "Normal chest radiograph"}'::jsonb,
     0.9460, 0.0210,
     '{"heatmap_uri": "s3://ai-hms-imaging/heatmaps/2026/09/10/cxr_gradcam_amit.png", "significant_activations": false}'::jsonb,
     TRUE, 'ed010101-0000-4000-8000-000000000001', '2026-09-10 11:40:00+05:30', 'Confirmed clear lung fields and normal cardiac silhouette.')
ON CONFLICT (id) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 18. AI AUDIT LOGS
-- -----------------------------------------------------------------------------
INSERT INTO ai.ai_audit_logs (id, user_id, patient_id, model_version_id, request_type, input_reference, output_reference, status, execution_duration_ms, ip_address)
VALUES
    ('ec010101-0000-4000-8000-000000000001', '723ae11e-b193-45f9-91e4-c873bc488624', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'ea010101-0000-4000-8000-000000000001', 'clinical_inference', 'encounter_m1010101_labs_vitals', 'prediction_aip10101', 'success', 64, '192.168.1.104'),
    ('ec010101-0000-4000-8000-000000000002', '723ae11e-b193-45f9-91e4-c873bc488624', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'ea010101-0000-4000-8000-000000000002', 'vision_inference', 'image_img10101_dicom_stream', 'prediction_aip10102', 'success', 285, '192.168.1.104'),
    ('ec010101-0000-4000-8000-000000000003', '723ae11e-b193-45f9-91e4-c873bc488624', 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', NULL, 'rag_orchestrator_query', 'qwen_2.5b_context_expansion_guidelines_lipid_management', 'rag_retrieval_success_3_docs', 'success', 42, '192.168.1.104')
ON CONFLICT (id) DO NOTHING;

COMMIT;
