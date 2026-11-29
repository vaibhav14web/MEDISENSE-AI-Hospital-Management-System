-- =============================================================================
-- Rollback: U031_model_rollback.sql
-- Description: Cleanly removes XGBoost outbreak forecaster from ai.ai_model_versions
-- =============================================================================

BEGIN;

DELETE FROM ai.ai_model_versions
WHERE id = 'ea010101-0000-4000-8000-000000000004';

COMMIT;
