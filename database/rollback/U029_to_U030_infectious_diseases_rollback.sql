-- =============================================================================
-- Rollback: U029_to_U030_infectious_diseases_rollback.sql
-- Description: Cleanly drops clinical.infectious_disease_surveillance table
-- =============================================================================

BEGIN;

DROP TABLE IF EXISTS clinical.infectious_disease_surveillance CASCADE;

COMMIT;
