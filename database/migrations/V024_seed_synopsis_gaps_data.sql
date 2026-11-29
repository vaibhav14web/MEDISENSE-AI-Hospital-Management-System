-- =============================================================================
-- Migration: V024_seed_synopsis_gaps_data.sql
-- Description: Synthetic demo seed data for synopsis gap extensions
--              (doctor availability, appointment times, symptom catalog,
--               drug interactions, allergies, dictations, chatbot sessions/messages)
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

-- -----------------------------------------------------------------------------
-- 1. CLINICAL SYMPTOM CATALOG (Kaggle fixed vocabulary baseline)
-- -----------------------------------------------------------------------------
INSERT INTO clinical.symptom_catalog (id, symptom_code, name, category, description)
VALUES
    ('ca010101-0000-4000-8000-000000000001', 'chest_pain', 'Chest Pain', 'Cardiovascular', 'Pain or discomfort in the chest area, pressure or squeezing'),
    ('ca010101-0000-4000-8000-000000000002', 'fatigue', 'Fatigue', 'General', 'Persistent feeling of tiredness or exhaustion not relieved by rest'),
    ('ca010101-0000-4000-8000-000000000003', 'itching', 'Itching', 'Dermatological', 'Uncomfortable, irritating sensation that creates urge to scratch'),
    ('ca010101-0000-4000-8000-000000000004', 'skin_rash', 'Skin Rash', 'Dermatological', 'Noticeable change in skin color, texture, or appearance'),
    ('ca010101-0000-4000-8000-000000000005', 'cough', 'Cough', 'Respiratory', 'Sudden, forceful expulsion of air from lungs'),
    ('ca010101-0000-4000-8000-000000000006', 'breathlessness', 'Breathlessness', 'Respiratory', 'Shortness of breath or difficulty breathing (dyspnea)'),
    ('ca010101-0000-4000-8000-000000000007', 'headache', 'Headache', 'Neurological', 'Pain or ache in any part of the head'),
    ('ca010101-0000-4000-8000-000000000008', 'joint_pain', 'Joint Pain', 'Musculoskeletal', 'Discomfort, aches, and soreness in body joints')
ON CONFLICT (symptom_code) DO NOTHING;

-- Map existing demo symptoms to catalog entries
UPDATE clinical.symptoms 
SET symptom_catalog_id = 'ca010101-0000-4000-8000-000000000001'
WHERE id = 'db010101-0000-4000-8000-000000000001' AND symptom_catalog_id IS NULL;

UPDATE clinical.symptoms 
SET symptom_catalog_id = 'ca010101-0000-4000-8000-000000000002'
WHERE id = 'db010101-0000-4000-8000-000000000002' AND symptom_catalog_id IS NULL;

-- -----------------------------------------------------------------------------
-- 2. HOSPITAL DOCTOR AVAILABILITY (Scheduling Optimizer 4.3)
-- -----------------------------------------------------------------------------
-- Dr. Rahul Sharma (Cardiology): Mon - Fri, 09:00 to 13:00 (slot duration 20 mins)
INSERT INTO hospital.doctor_availability (id, doctor_id, day_of_week, start_time, end_time, slot_duration_minutes, is_active)
VALUES
    ('cb010101-0000-4000-8000-000000000001', 'ed010101-0000-4000-8000-000000000001', 1, '09:00:00', '13:00:00', 20, TRUE), -- Monday
    ('cb010101-0000-4000-8000-000000000002', 'ed010101-0000-4000-8000-000000000001', 3, '09:00:00', '13:00:00', 20, TRUE), -- Wednesday
    ('cb010101-0000-4000-8000-000000000003', 'ed010101-0000-4000-8000-000000000001', 5, '09:00:00', '13:00:00', 20, TRUE), -- Friday
-- Dr. Priya Patel (Neurology): Tue & Thu, 10:00 to 15:00 (slot duration 30 mins)
    ('cb010101-0000-4000-8000-000000000004', 'ed020202-0000-4000-8000-000000000002', 2, '10:00:00', '15:00:00', 30, TRUE), -- Tuesday
    ('cb010101-0000-4000-8000-000000000005', 'ed020202-0000-4000-8000-000000000002', 4, '10:00:00', '15:00:00', 30, TRUE)  -- Thursday
ON CONFLICT (id) DO NOTHING;

-- Populate consultation start/end duration telemetry on demo appointment
UPDATE hospital.appointments
SET started_at = '2026-09-10 10:02:00+05:30',
    ended_at   = '2026-09-10 10:28:00+05:30'
WHERE id = 'ba010101-0000-4000-8000-000000000001' AND started_at IS NULL;

-- -----------------------------------------------------------------------------
-- 3. PHARMACY DRUG INTERACTIONS (Interaction/Allergy Filtering 4.2)
-- -----------------------------------------------------------------------------
-- Interaction between Atorvastatin and Metformin (Hypoglycemia risk / metabolic interaction)
-- Interaction between Atorvastatin and Amoxicillin
INSERT INTO pharmacy.drug_interactions (id, drug_a, drug_b, severity, mechanism, management)
VALUES
    ('cc010101-0000-4000-8000-000000000001', 
     'dc010101-0000-4000-8000-000000000001', -- Atorvastatin
     'dc010101-0000-4000-8000-000000000002', -- Metformin
     'moderate',
     'Concurrent use may moderately alter blood glucose regulation and increase risk of lactic acidosis or myopathy under impaired renal clearance.',
     'Monitor fasting blood glucose and renal parameters periodically.'),
    ('cc010101-0000-4000-8000-000000000002', 
     'dc010101-0000-4000-8000-000000000003', -- Paracetamol
     'dc010101-0000-4000-8000-000000000001', -- Atorvastatin
     'mild',
     'High-dose acetaminophen may compete for hepatic CYP450 metabolism pathway with statins.',
     'Advise patient not to exceed 2000mg/day of paracetamol during chronic statin therapy.')
ON CONFLICT (drug_a, drug_b) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 4. CLINICAL ALLERGIES (Allergy Safety Filtering 4.2)
-- -----------------------------------------------------------------------------
-- Patient Amit Kumar is allergic to Amoxicillin (Penicillin class)
INSERT INTO clinical.allergies (id, patient_id, allergen, allergen_type, severity, reaction, status, medication_id, recorded_at)
VALUES
    ('cd010101-0000-4000-8000-000000000001', 
     'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', 
     'Amoxicillin (Penicillin Class)', 
     'drug', 
     'severe', 
     'Urticaria (hives), facial swelling, and mild bronchospasm following oral dose in childhood', 
     'active', 
     'dc010101-0000-4000-8000-000000000004', 
     '2026-09-10 09:50:00+05:30')
ON CONFLICT (id) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 5. CLINICAL DICTATIONS (Voice Prescriptions 4.6)
-- -----------------------------------------------------------------------------
INSERT INTO clinical.dictations (id, prescription_id, doctor_id, patient_id, medical_record_id, audio_file_uri, audio_format, duration_seconds, raw_transcript, structured_output, confidence, status)
VALUES
    ('ce010101-0000-4000-8000-000000000001',
     'de010101-0000-4000-8000-000000000001', -- Linked to Atorvastatin prescription
     'ed010101-0000-4000-8000-000000000001', -- Dr. Rahul Sharma
     'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6', -- Patient Amit Kumar
     'bc010101-0000-4000-8000-000000000001',
     's3://ai-hms-audio/dictations/2026/09/10/rx_drsharma_amit_atorvastatin.wav',
     'audio/wav',
     18.5,
     'Prescribe Atorvastatin 10 milligrams tablet once daily at bedtime for 30 days. Advise patient to take with water and avoid grapefruit juice.',
     '{"medication": "Atorvastatin", "strength": "10 mg", "form": "Tablet", "frequency": "Once daily at bedtime", "duration": "30 days", "route": "Oral"}'::jsonb,
     0.9780,
     'completed')
ON CONFLICT (id) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 6. AI CHAT SESSIONS & MESSAGES (Clinical Chatbot 4.4)
-- -----------------------------------------------------------------------------
INSERT INTO ai.chat_sessions (id, user_id, patient_id, session_title, status, context)
VALUES
    ('cf010101-0000-4000-8000-000000000001',
     '6b39e391-ca4b-4e81-9157-1bafc2052d84', -- Amit Kumar's user account
     'bcc5ce7f-3648-4dfb-b21a-8bd32ec9d6e6',
     'Chest Discomfort & Statin Side-Effect Guidance',
     'handed_off',
     '{"intent": "symptom_inquiry", "source": "patient_portal", "active_prescription": "Atorvastatin 10mg"}'::jsonb)
ON CONFLICT (id) DO NOTHING;

INSERT INTO ai.chat_messages (id, session_id, sender_role, message_text, cited_sources, confidence, handed_off, handed_off_to)
VALUES
    ('cf020101-0000-4000-8000-000000000001',
     'cf010101-0000-4000-8000-000000000001',
     'user',
     'I started Atorvastatin yesterday and feel slight aching in my calf muscles. Should I be concerned?',
     '[]'::jsonb,
     NULL,
     FALSE,
     NULL),
    ('cf020101-0000-4000-8000-000000000002',
     'cf010101-0000-4000-8000-000000000001',
     'assistant',
     'Mild muscle aches can occasionally occur with statins. However, because you previously presented with exertional discomfort, muscle pain requires prompt clinical evaluation to rule out statin-associated myopathy. I am escalating this conversation to your cardiologist, Dr. Rahul Sharma.',
     '[{"source": "AHA/ACC 2018 Cholesterol Guidelines", "section": "Statin Safety & Muscle Symptoms", "url": "guidelines.ahajournals.org/cholesterol"}]'::jsonb,
     0.9420,
     TRUE,
     'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;

COMMIT;
