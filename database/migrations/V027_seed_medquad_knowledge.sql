-- =============================================================================
-- Migration: V027_seed_medquad_knowledge.sql
-- Description: Fast bulk ingestion of MedQuAD corpus (16407 clinical QA records)
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

\copy ai.clinical_knowledge_base (id, document_id, source, source_url, focus, category, synonyms, question_id, question_type, question, answer) FROM 'F:/AI_HMS_DATA/datasets/medquad_clinical_knowledge.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');

COMMIT;
