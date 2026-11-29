-- =============================================================================
-- Rollback: U026_to_U027_medquad_rollback.sql
-- Description: Teardown of ai.clinical_knowledge_base table and MedQuAD data
-- =============================================================================

BEGIN;

DROP TABLE IF EXISTS ai.clinical_knowledge_base CASCADE;

COMMIT;
