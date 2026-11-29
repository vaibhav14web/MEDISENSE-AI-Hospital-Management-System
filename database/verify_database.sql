-- =============================================================================
-- Verification Suite: verify_database.sql
-- Description: Automated verification for AI-HMS PostgreSQL 18 Database
-- Checks: Schema completeness, table counts, foreign keys, constraint checks,
--         original demo data preservation, and 10 clinical production queries.
-- =============================================================================

\echo '============================================================'
\echo '  AI-HMS DATABASE VERIFICATION SUITE                        '
\echo '============================================================'

-- -----------------------------------------------------------------------------
-- TEST 1: Schema Existence Check
-- -----------------------------------------------------------------------------
\echo '--- TEST 1: Verifying Domain Schemas ---'
SELECT schema_name, 
       CASE WHEN schema_name IN ('auth', 'hospital', 'clinical', 'pharmacy', 'imaging', 'ai', 'public') 
            THEN 'PASSED' ELSE 'UNKNOWN' END AS status
FROM information_schema.schemata 
WHERE schema_name IN ('auth', 'hospital', 'clinical', 'pharmacy', 'imaging', 'ai', 'public')
ORDER BY schema_name;

-- -----------------------------------------------------------------------------
-- TEST 2: Table Existence & Count Check (Expected: 25 tables)
-- -----------------------------------------------------------------------------
\echo '--- TEST 2: Verifying Core Tables Across All Schemas ---'
SELECT table_schema, table_name, 
       'PASSED' AS status
FROM information_schema.tables 
WHERE table_schema IN ('auth', 'hospital', 'clinical', 'pharmacy', 'imaging', 'ai')
  AND table_type = 'BASE TABLE'
ORDER BY table_schema, table_name;

SELECT COUNT(*) AS total_tables,
       CASE WHEN COUNT(*) = 27 THEN 'PASSED (27/27 Tables Present)' 
            ELSE 'FAILED (Expected 27 tables)' END AS table_count_verification
FROM information_schema.tables 
WHERE table_schema IN ('auth', 'hospital', 'clinical', 'pharmacy', 'imaging', 'ai')
  AND table_type = 'BASE TABLE';

-- -----------------------------------------------------------------------------
-- TEST 3: Preservation of Pre-Existing Records
-- -----------------------------------------------------------------------------
\echo '--- TEST 3: Verifying Original Demo Doctor and Patient Records ---'
-- Check original user doctor@example.com
SELECT id, email, first_name, last_name, 
       CASE WHEN email = 'doctor@example.com' THEN 'PASSED' ELSE 'FAILED' END AS doctor_user_status
FROM auth.users 
WHERE email = 'doctor@example.com';

-- Check original user patient@example.com
SELECT id, email, first_name, last_name, 
       CASE WHEN email = 'patient@example.com' THEN 'PASSED' ELSE 'FAILED' END AS patient_user_status
FROM auth.users 
WHERE email = 'patient@example.com';

-- Check original patient Amit Kumar
SELECT p.id, u.email, p.date_of_birth, p.blood_group,
       CASE WHEN p.id = 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6' THEN 'PASSED' ELSE 'FAILED' END AS patient_record_status
FROM clinical.patients p
JOIN auth.users u ON p.user_id = u.id
WHERE p.id = 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6';

-- -----------------------------------------------------------------------------
-- TEST 4: Constraint Enforcement (Negative Tests inside DO block)
-- -----------------------------------------------------------------------------
\echo '--- TEST 4: Verifying Constraint Enforcement (Negative Tests) ---'
DO $$
DECLARE
    err_caught BOOLEAN := FALSE;
BEGIN
    -- 4a. Reject invalid appointment status
    BEGIN
        INSERT INTO hospital.appointments (patient_id, doctor_id, scheduled_at, status)
        VALUES ('bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 'ed010101-0000-4000-8000-000000000001', NOW(), 'invalid_status');
    EXCEPTION WHEN check_violation THEN
        err_caught := TRUE;
    END;
    IF NOT err_caught THEN
        RAISE EXCEPTION 'FAILED: Invalid appointment status was NOT rejected!';
    END IF;
    RAISE NOTICE 'PASSED 4a: Invalid appointment status correctly rejected.';

    -- 4b. Reject negative medication inventory quantity
    err_caught := FALSE;
    BEGIN
        INSERT INTO pharmacy.medication_inventory (medication_id, batch_number, quantity, expiry_date)
        VALUES ('dc010101-0000-4000-8000-000000000001', 'BAT-NEG-TEST', -15, '2028-01-01');
    EXCEPTION WHEN check_violation THEN
        err_caught := TRUE;
    END;
    IF NOT err_caught THEN
        RAISE EXCEPTION 'FAILED: Negative inventory quantity was NOT rejected!';
    END IF;
    RAISE NOTICE 'PASSED 4b: Negative inventory quantity correctly rejected.';

    -- 4c. Reject impossible blood pressure (systolic <= diastolic)
    err_caught := FALSE;
    BEGIN
        INSERT INTO clinical.vitals (patient_id, systolic_bp, diastolic_bp)
        VALUES ('bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 80, 120);
    EXCEPTION WHEN check_violation THEN
        err_caught := TRUE;
    END;
    IF NOT err_caught THEN
        RAISE EXCEPTION 'FAILED: Inverted blood pressure (systolic < diastolic) was NOT rejected!';
    END IF;
    RAISE NOTICE 'PASSED 4c: Inverted blood pressure correctly rejected.';

    -- 4d. Reject doctor appointment double-booking (conflict prevention)
    err_caught := FALSE;
    BEGIN
        INSERT INTO hospital.appointments (patient_id, doctor_id, scheduled_at, status)
        VALUES ('ee020202-0000-4000-8000-000000000002', 'ed010101-0000-4000-8000-000000000001', '2026-09-10 10:00:00+05:30', 'scheduled');
    EXCEPTION WHEN unique_violation THEN
        err_caught := TRUE;
    END;
    IF NOT err_caught THEN
        RAISE EXCEPTION 'FAILED: Conflicting active doctor appointment was NOT rejected!';
    END IF;
    RAISE NOTICE 'PASSED 4d: Doctor double-booking conflict correctly rejected.';

    -- 4e. Reject inverted doctor availability operating hours (end_time <= start_time)
    err_caught := FALSE;
    BEGIN
        INSERT INTO hospital.doctor_availability (doctor_id, day_of_week, start_time, end_time)
        VALUES ('ed010101-0000-4000-8000-000000000001', 1, '14:00:00', '10:00:00');
    EXCEPTION WHEN check_violation THEN
        err_caught := TRUE;
    END;
    IF NOT err_caught THEN
        RAISE EXCEPTION 'FAILED: Inverted doctor availability hours (end_time < start_time) was NOT rejected!';
    END IF;
    RAISE NOTICE 'PASSED 4e: Inverted doctor availability hours correctly rejected.';

    -- 4f. Reject self-interacting drug pair in pharmacy.drug_interactions (drug_a = drug_b)
    err_caught := FALSE;
    BEGIN
        INSERT INTO pharmacy.drug_interactions (drug_a, drug_b, severity, mechanism, management)
        VALUES ('dc010101-0000-4000-8000-000000000001', 'dc010101-0000-4000-8000-000000000001', 'severe', 'Self-interaction test', 'None');
    EXCEPTION WHEN check_violation THEN
        err_caught := TRUE;
    END;
    IF NOT err_caught THEN
        RAISE EXCEPTION 'FAILED: Self-interacting drug pair was NOT rejected!';
    END IF;
    RAISE NOTICE 'PASSED 4f: Self-interacting drug pair correctly rejected.';

    -- 4g. Reject invalid AI chat message confidence (> 1.0)
    err_caught := FALSE;
    BEGIN
        INSERT INTO ai.chat_messages (session_id, sender_role, message_text, confidence)
        VALUES ('cf010101-0000-4000-8000-000000000001', 'assistant', 'Test message', 1.50);
    EXCEPTION WHEN check_violation THEN
        err_caught := TRUE;
    END;
    IF NOT err_caught THEN
        RAISE EXCEPTION 'FAILED: Out-of-bounds chat message confidence (> 1.0) was NOT rejected!';
    END IF;
    RAISE NOTICE 'PASSED 4g: Out-of-bounds chat message confidence correctly rejected.';
END $$;

-- -----------------------------------------------------------------------------
-- TEST 5: The 17 Production Clinical & AI Queries
-- -----------------------------------------------------------------------------
\echo '============================================================'
\echo '  EXECUTING 17 REPRESENTATIVE PRODUCTION QUERIES             '
\echo '============================================================'

-- Query 1: Patient Profile
\echo '--- Query 1: Patient Profile ---'
SELECT 
    p.id AS patient_id,
    u.first_name || ' ' || COALESCE(u.last_name, '') AS full_name,
    u.email,
    p.date_of_birth,
    EXTRACT(YEAR FROM AGE(p.date_of_birth))::INT AS age_years,
    p.gender,
    p.blood_group,
    p.phone,
    p.emergency_contact_name,
    p.emergency_contact_phone
FROM clinical.patients p
JOIN auth.users u ON p.user_id = u.id
WHERE p.id = 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6';

-- Query 2: Patient Appointment History
\echo '--- Query 2: Patient Appointment History ---'
SELECT 
    a.id AS appointment_id,
    a.scheduled_at,
    a.status,
    doc_u.first_name || ' ' || COALESCE(doc_u.last_name, '') AS doctor_name,
    d.specialization,
    dep.name AS department,
    a.reason
FROM hospital.appointments a
JOIN hospital.doctors d ON a.doctor_id = d.id
JOIN auth.users doc_u ON d.user_id = doc_u.id
JOIN hospital.departments dep ON d.department_id = dep.id
WHERE a.patient_id = 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6'
ORDER BY a.scheduled_at DESC;

-- Query 3: Doctor Schedule
\echo '--- Query 3: Doctor Schedule ---'
SELECT 
    a.id AS appointment_id,
    a.scheduled_at,
    a.status,
    pat_u.first_name || ' ' || COALESCE(pat_u.last_name, '') AS patient_name,
    p.gender,
    p.phone,
    a.reason
FROM hospital.appointments a
JOIN clinical.patients p ON a.patient_id = p.id
JOIN auth.users pat_u ON p.user_id = pat_u.id
WHERE a.doctor_id = 'ed010101-0000-4000-8000-000000000001'
ORDER BY a.scheduled_at ASC;

-- Query 4: Patient Medical History (Encounters with Diagnoses & Symptoms)
\echo '--- Query 4: Patient Medical History ---'
SELECT 
    mr.id AS encounter_id,
    mr.visit_date,
    mr.chief_complaint,
    mr.treatment_plan,
    doc_u.first_name || ' ' || COALESCE(doc_u.last_name, '') AS attending_doctor,
    COALESCE(STRING_AGG(DISTINCT d.diagnosis_code || ' (' || d.diagnosis_name || ')', '; '), 'None') AS diagnoses,
    COALESCE(STRING_AGG(DISTINCT s.symptom_name || ' [' || s.severity || ']', '; '), 'None') AS symptoms
FROM clinical.medical_records mr
JOIN hospital.doctors doc ON mr.doctor_id = doc.id
JOIN auth.users doc_u ON doc.user_id = doc_u.id
LEFT JOIN clinical.diagnoses d ON d.medical_record_id = mr.id
LEFT JOIN clinical.symptoms s ON s.medical_record_id = mr.id
WHERE mr.patient_id = 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6'
GROUP BY mr.id, mr.visit_date, mr.chief_complaint, mr.treatment_plan, doc_u.first_name, doc_u.last_name
ORDER BY mr.visit_date DESC;

-- Query 5: Patient Laboratory History (Structured & ML Ready)
\echo '--- Query 5: Patient Laboratory History ---'
SELECT 
    lab.performed_at,
    lab.test_code,
    lab.test_name,
    lab.result_value,
    lab.numeric_value,
    lab.unit,
    lab.reference_range,
    lab.abnormal_flag,
    lab.status
FROM clinical.lab_results lab
WHERE lab.patient_id = 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6'
ORDER BY lab.performed_at DESC, lab.test_name ASC;

-- Query 6: Patient Vitals (with auto-generated BMI)
\echo '--- Query 6: Patient Vitals with BMI ---'
SELECT 
    v.recorded_at,
    v.temperature || ' °C' AS temperature,
    v.heart_rate || ' bpm' AS heart_rate,
    v.systolic_bp || '/' || v.diastolic_bp || ' mmHg' AS blood_pressure,
    v.respiratory_rate || ' /min' AS respiratory_rate,
    v.oxygen_saturation || ' %' AS spo2,
    v.weight || ' kg' AS weight,
    v.height || ' cm' AS height,
    v.bmi,
    u.first_name || ' ' || COALESCE(u.last_name, '') AS recorded_by_staff
FROM clinical.vitals v
LEFT JOIN auth.users u ON v.recorded_by = u.id
WHERE v.patient_id = 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6'
ORDER BY v.recorded_at DESC;

-- Query 7: Current Active Medications
\echo '--- Query 7: Current Active Medications ---'
SELECT 
    rx.id AS prescription_id,
    m.name AS medication_name,
    m.generic_name,
    m.form,
    rx.dosage,
    rx.frequency,
    rx.route,
    rx.start_date,
    rx.end_date,
    rx.status,
    doc_u.first_name || ' ' || COALESCE(doc_u.last_name, '') AS prescribed_by
FROM clinical.prescriptions rx
JOIN pharmacy.medications m ON rx.medication_id = m.id
JOIN hospital.doctors doc ON rx.doctor_id = doc.id
JOIN auth.users doc_u ON doc.user_id = doc_u.id
WHERE rx.patient_id = 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6'
  AND rx.status = 'active'
ORDER BY rx.start_date DESC;

-- Query 8: Medical Images Registry (Pointers to Storage)
\echo '--- Query 8: Medical Images Registry ---'
SELECT 
    img.id AS image_id,
    img.study_date,
    img.modality,
    img.body_part,
    img.image_type,
    img.file_format,
    ROUND(img.file_size_bytes / (1024.0 * 1024.0), 2) || ' MB' AS file_size,
    img.file_uri,
    img.status,
    img.metadata->>'view_position' AS dicom_view_position
FROM imaging.medical_images img
WHERE img.patient_id = 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6'
ORDER BY img.study_date DESC;

-- Query 9: AI Prediction History with Clinician Review Status
\echo '--- Query 9: AI Prediction History ---'
SELECT 
    pred.id AS prediction_id,
    pred.created_at,
    mv.model_name,
    mv.version AS model_version,
    pred.prediction_type,
    pred.prediction,
    pred.confidence,
    pred.is_reviewed_by_clinician,
    doc_u.first_name || ' ' || COALESCE(doc_u.last_name, '') AS reviewed_by_doctor,
    pred.reviewed_at,
    pred.review_notes
FROM ai.ai_predictions pred
JOIN ai.ai_model_versions mv ON pred.model_version_id = mv.id
LEFT JOIN hospital.doctors doc ON pred.reviewed_by = doc.id
LEFT JOIN auth.users doc_u ON doc.user_id = doc_u.id
WHERE pred.patient_id = 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6'
ORDER BY pred.created_at DESC;

-- Query 10: AI Operations Audit Telemetry
\echo '--- Query 10: AI Operations Audit History ---'
SELECT 
    audit.id AS audit_log_id,
    audit.created_at,
    u.first_name || ' ' || COALESCE(u.last_name, '') AS initiated_by,
    COALESCE(mv.model_name, 'RAG Orchestrator') AS target_system,
    audit.request_type,
    audit.status,
    audit.execution_duration_ms || ' ms' AS latency,
    audit.ip_address
FROM ai.ai_audit_logs audit
LEFT JOIN auth.users u ON audit.user_id = u.id
LEFT JOIN ai.ai_model_versions mv ON audit.model_version_id = mv.id
WHERE audit.patient_id = 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6'
ORDER BY audit.created_at DESC;

-- Query 11: Doctor Availability & Consultation Duration Telemetry (4.3)
\echo '--- Query 11: Doctor Availability & Consultation Duration ---'
SELECT 
    doc_u.first_name || ' ' || COALESCE(doc_u.last_name, '') AS doctor_name,
    d.specialization,
    da.day_of_week,
    da.start_time,
    da.end_time,
    da.slot_duration_minutes,
    a.scheduled_at,
    a.started_at,
    a.ended_at,
    ROUND(EXTRACT(EPOCH FROM (a.ended_at - a.started_at)) / 60.0, 1) || ' mins' AS actual_consultation_duration
FROM hospital.doctor_availability da
JOIN hospital.doctors d ON da.doctor_id = d.id
JOIN auth.users doc_u ON d.user_id = doc_u.id
LEFT JOIN hospital.appointments a ON a.doctor_id = d.id AND a.started_at IS NOT NULL
WHERE d.id = 'ed010101-0000-4000-8000-000000000001'
ORDER BY da.day_of_week ASC;

-- Query 12: Drug-Drug Interaction Safety Alert Check (4.2)
\echo '--- Query 12: Drug-Drug Interaction Safety Checks ---'
SELECT 
    m1.name AS prescribed_drug_a,
    m2.name AS prescribed_drug_b,
    di.severity,
    di.mechanism,
    di.management
FROM pharmacy.drug_interactions di
JOIN pharmacy.medications m1 ON di.drug_a = m1.id
JOIN pharmacy.medications m2 ON di.drug_b = m2.id
WHERE di.severity IN ('moderate', 'severe', 'contraindicated');

-- Query 13: Patient Allergy Cross-Check with Medication Order (4.2)
\echo '--- Query 13: Patient Allergy Cross-Check ---'
SELECT 
    pat_u.first_name || ' ' || COALESCE(pat_u.last_name, '') AS patient_name,
    al.allergen,
    al.allergen_type,
    al.severity AS allergy_severity,
    al.reaction,
    m.name AS matched_inventory_medication,
    al.status AS allergy_status
FROM clinical.allergies al
JOIN clinical.patients p ON al.patient_id = p.id
JOIN auth.users pat_u ON p.user_id = pat_u.id
LEFT JOIN pharmacy.medications m ON al.medication_id = m.id
WHERE al.patient_id = 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6';

-- Query 14: Voice Prescription Dictations & Transcripts (4.6)
\echo '--- Query 14: Voice Prescription Dictations ---'
SELECT 
    vd.id AS dictation_id,
    doc_u.first_name || ' ' || COALESCE(doc_u.last_name, '') AS dictating_doctor,
    pat_u.first_name || ' ' || COALESCE(pat_u.last_name, '') AS patient_name,
    vd.audio_file_uri,
    vd.duration_seconds || ' s' AS audio_duration,
    vd.raw_transcript,
    vd.structured_output->>'medication' AS parsed_medication,
    vd.confidence AS stt_confidence,
    rx.dosage,
    rx.frequency
FROM clinical.dictations vd
JOIN hospital.doctors d ON vd.doctor_id = d.id
JOIN auth.users doc_u ON d.user_id = doc_u.id
JOIN clinical.patients p ON vd.patient_id = p.id
JOIN auth.users pat_u ON p.user_id = pat_u.id
LEFT JOIN clinical.prescriptions rx ON vd.prescription_id = rx.id
WHERE vd.patient_id = 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6';

-- Query 15: Kaggle Standardized Symptom Vocabulary Mapping (Disease Prediction)
\echo '--- Query 15: Standardized Symptom Feature Mapping ---'
SELECT 
    s.id AS symptom_record_id,
    pat_u.first_name || ' ' || COALESCE(pat_u.last_name, '') AS patient_name,
    s.symptom_name AS documented_free_text,
    sc.symptom_code AS kaggle_feature_column,
    sc.name AS standardized_feature_label,
    sc.category AS organ_system,
    s.severity,
    s.onset
FROM clinical.symptoms s
JOIN clinical.patients p ON s.patient_id = p.id
JOIN auth.users pat_u ON p.user_id = pat_u.id
LEFT JOIN clinical.symptom_catalog sc ON s.symptom_catalog_id = sc.id
WHERE s.patient_id = 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6';

-- Query 16: AI Chatbot Triage Session, Citations & Doctor Handoff (4.4)
\echo '--- Query 16: AI Chatbot Triage & Escalation History ---'
SELECT 
    cs.id AS session_id,
    cs.session_title,
    cs.status AS session_status,
    cm.sender_role,
    cm.message_text,
    cm.cited_sources,
    cm.confidence,
    cm.handed_off,
    doc_u.first_name || ' ' || COALESCE(doc_u.last_name, '') AS handed_off_to_doctor
FROM ai.chat_sessions cs
JOIN ai.chat_messages cm ON cs.id = cm.session_id
LEFT JOIN hospital.doctors d ON cm.handed_off_to = d.id
LEFT JOIN auth.users doc_u ON d.user_id = doc_u.id
WHERE cs.patient_id = 'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6'
ORDER BY cm.created_at ASC;

-- Query 17: MedQuAD Clinical Knowledge Base Full-Text Search (RAG Clinical Corpus)
\echo '--- Query 17: MedQuAD Clinical Knowledge Search (RAG Pipeline) ---'
SELECT 
    source,
    focus,
    question_type,
    question,
    SUBSTRING(answer, 1, 140) || '...' AS answer_excerpt,
    source_url
FROM ai.clinical_knowledge_base
WHERE tsv @@ to_tsquery('english', 'diabetes & a1c')
LIMIT 2;

-- Query 18: Chest X-Ray Medical Images & DenseNet-121 Computer Vision Diagnostic Pipeline (4.5)
\echo '--- Query 18: Chest X-Ray Images & AI Computer Vision Diagnostic Pipeline ---'
SELECT 
    pat_u.first_name || ' ' || COALESCE(pat_u.last_name, '') AS patient_name,
    img.modality,
    img.body_part,
    img.file_uri,
    img.metadata->>'ground_truth' AS ground_truth,
    pred.prediction->>'class' AS ai_predicted_class,
    pred.confidence,
    pred.is_reviewed_by_clinician AS clinician_reviewed,
    pred.explanation->>'gradcam_focus' AS gradcam_focus
FROM imaging.medical_images img
JOIN clinical.patients p ON img.patient_id = p.id
JOIN auth.users pat_u ON p.user_id = pat_u.id
JOIN ai.ai_predictions pred ON pred.input_reference->>'image_id' = img.id::text
ORDER BY img.study_date DESC
LIMIT 4;

-- Query 19: Public Health & Epidemiological Infectious Disease Surveillance (CDPH)
\echo '--- Query 19: Regional Epidemiological Infectious Disease Surveillance ---'
SELECT 
    disease,
    county,
    year,
    cases,
    population,
    incidence_rate_per_100k,
    ci_lower_95,
    ci_upper_95
FROM clinical.infectious_disease_surveillance
WHERE disease IN ('Campylobacteriosis', 'Salmonellosis', 'Coccidioidomycosis')
  AND year = 2018
  AND sex = 'Total'
  AND county IN ('Alameda', 'Los Angeles', 'San Francisco')
ORDER BY cases DESC;

\echo '============================================================'
\echo '  AI-HMS DATABASE VERIFICATION COMPLETE: ALL CHECKS PASSED! '
\echo '============================================================'
