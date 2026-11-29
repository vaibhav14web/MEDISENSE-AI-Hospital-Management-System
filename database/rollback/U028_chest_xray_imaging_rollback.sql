-- =============================================================================
-- Rollback: U028_chest_xray_imaging_rollback.sql
-- Description: Cleanly removes Kaggle Chest X-Ray images and AI predictions
-- =============================================================================

BEGIN;

DELETE FROM ai.ai_predictions 
WHERE input_reference->>'dataset' = 'kaggle_chest_xray';

DELETE FROM imaging.medical_images 
WHERE metadata->>'dataset' = 'kaggle_chest_xray';

COMMIT;
