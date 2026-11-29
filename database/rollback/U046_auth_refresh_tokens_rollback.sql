-- =============================================================================
-- Rollback: U046_auth_refresh_tokens_rollback.sql
-- Description: Removes auth.refresh_tokens and its indexes created by V046.
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

DROP INDEX IF EXISTS auth.idx_auth_refresh_tokens_expires_at;
DROP INDEX IF EXISTS auth.idx_auth_refresh_tokens_user_active;
DROP INDEX IF EXISTS auth.idx_auth_refresh_tokens_family_id;
DROP TABLE IF EXISTS auth.refresh_tokens;

COMMIT;
