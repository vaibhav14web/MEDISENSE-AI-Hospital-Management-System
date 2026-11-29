-- =============================================================================
-- Master Migration Runner: apply_migrations.sql
-- Description: Executes all AI-HMS migrations V001 to V017 in transactional sequence
-- Engine: PostgreSQL 18
-- =============================================================================

\echo '------------------------------------------------------------'
\echo '  AI-HMS PostgreSQL 18 — Executing Migrations V001 -> V017  '
\echo '------------------------------------------------------------'

\echo 'Applying V001: Baseline schema & tables...'
\i f:/AI_HMS_DATA/database/migrations/V001_initial_existing_schema.sql

\echo 'Applying V002: updated_at trigger function...'
\i f:/AI_HMS_DATA/database/migrations/V002_updated_at_trigger.sql

\echo 'Applying V003: hospital.appointments...'
\i f:/AI_HMS_DATA/database/migrations/V003_hospital_appointments.sql

\echo 'Applying V004: clinical.medical_records...'
\i f:/AI_HMS_DATA/database/migrations/V004_clinical_medical_records.sql

\echo 'Applying V005: clinical.vitals...'
\i f:/AI_HMS_DATA/database/migrations/V005_clinical_vitals.sql

\echo 'Applying V006: clinical.lab_results...'
\i f:/AI_HMS_DATA/database/migrations/V006_clinical_lab_results.sql

\echo 'Applying V007: clinical.diagnoses...'
\i f:/AI_HMS_DATA/database/migrations/V007_clinical_diagnoses.sql

\echo 'Applying V008: clinical.symptoms...'
\i f:/AI_HMS_DATA/database/migrations/V008_clinical_symptoms.sql

\echo 'Applying V009: pharmacy.medications...'
\i f:/AI_HMS_DATA/database/migrations/V009_pharmacy_medications.sql

\echo 'Applying V010: pharmacy.medication_inventory...'
\i f:/AI_HMS_DATA/database/migrations/V010_pharmacy_inventory.sql

\echo 'Applying V011: clinical.prescriptions...'
\i f:/AI_HMS_DATA/database/migrations/V011_clinical_prescriptions.sql

\echo 'Applying V012: imaging.medical_images...'
\i f:/AI_HMS_DATA/database/migrations/V012_imaging_medical_images.sql

\echo 'Applying V013: ai.ai_model_versions...'
\i f:/AI_HMS_DATA/database/migrations/V013_ai_model_versions.sql

\echo 'Applying V014: ai.ai_predictions...'
\i f:/AI_HMS_DATA/database/migrations/V014_ai_predictions.sql

\echo 'Applying V015: ai.ai_audit_logs...'
\i f:/AI_HMS_DATA/database/migrations/V015_ai_audit_logs.sql

\echo 'Applying V016: Performance and composite indexes...'
\i f:/AI_HMS_DATA/database/migrations/V016_performance_indexes.sql

\echo 'Applying V017: Synthetic demo seed data...'
\i f:/AI_HMS_DATA/database/migrations/V017_seed_demo_data.sql

\echo 'Applying V018: hospital.doctor_availability & appointment times (4.3)...'
\i f:/AI_HMS_DATA/database/migrations/V018_hospital_doctor_availability_and_appointment_times.sql

\echo 'Applying V019: clinical.symptom_catalog & fixed vocabulary FK...'
\i f:/AI_HMS_DATA/database/migrations/V019_clinical_symptom_catalog.sql

\echo 'Applying V020: pharmacy.drug_interactions & clinical.allergies (4.2)...'
\i f:/AI_HMS_DATA/database/migrations/V020_clinical_allergies_and_pharmacy_interactions.sql

\echo 'Applying V021: clinical.dictations voice prescriptions (4.6)...'
\i f:/AI_HMS_DATA/database/migrations/V021_clinical_dictations.sql

\echo 'Applying V022: ai.chat_sessions & ai.chat_messages (4.4)...'
\i f:/AI_HMS_DATA/database/migrations/V022_ai_chat_sessions_messages.sql

\echo 'Applying V023: Performance indexes for synopsis gap extensions...'
\i f:/AI_HMS_DATA/database/migrations/V023_performance_indexes_synopsis_gaps.sql

\echo 'Applying V024: Seed demo data for synopsis gap extensions...'
\i f:/AI_HMS_DATA/database/migrations/V024_seed_synopsis_gaps_data.sql

\echo 'Applying V025: Synthea synthetic patient cohort import...'
\i f:/AI_HMS_DATA/database/migrations/V025_seed_synthea_cohort.sql

\echo 'Applying V026: ai.clinical_knowledge_base schema & full-text search indexes...'
\i f:/AI_HMS_DATA/database/migrations/V026_ai_clinical_knowledge_base.sql

\echo 'Applying V027: MedQuAD clinical question-answering corpus bulk seed...'
\i f:/AI_HMS_DATA/database/migrations/V027_seed_medquad_knowledge.sql

\echo 'Applying V028: Kaggle chest x-ray imaging cohort & computer vision predictions...'
\i f:/AI_HMS_DATA/database/migrations/V028_seed_chest_xray_imaging.sql

\echo 'Applying V029: clinical.infectious_disease_surveillance schema & indexes...'
\i f:/AI_HMS_DATA/database/migrations/V029_clinical_infectious_disease_surveillance.sql

\echo 'Applying V030: CDPH epidemiological infectious disease surveillance bulk seed...'
\i f:/AI_HMS_DATA/database/migrations/V030_seed_infectious_disease_surveillance.sql

\echo 'Applying V031: Register XGBoost Outbreak Forecaster in ai.ai_model_versions...'
\i f:/AI_HMS_DATA/database/migrations/V031_register_infectious_disease_model.sql

\echo '------------------------------------------------------------'
\echo '  All Migrations (V001 -> V031) Applied Successfully!       '
\echo '------------------------------------------------------------'
