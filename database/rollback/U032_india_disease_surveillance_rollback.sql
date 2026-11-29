-- =============================================================================
-- Rollback: U032_india_disease_surveillance_rollback.sql
-- Description: Drops clinical.india_disease_surveillance
-- =============================================================================

BEGIN;

DROP TABLE IF EXISTS clinical.india_disease_surveillance CASCADE;

COMMIT;
