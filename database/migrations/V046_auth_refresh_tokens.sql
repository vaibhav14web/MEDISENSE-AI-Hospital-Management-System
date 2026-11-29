-- =============================================================================
-- Migration: V046_auth_refresh_tokens.sql
-- Description: Server-side refresh-token registry supporting rotation tracking,
--              family-wide reuse detection, and targeted/user-wide revocation.
--              Stores jti + family_id only (no raw token or token hash).
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS auth.refresh_tokens (
    jti UUID PRIMARY KEY,
    family_id UUID NOT NULL,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    issued_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL,
    rotated_at TIMESTAMPTZ NULL,
    replaced_by_jti UUID NULL,
    revoked_at TIMESTAMPTZ NULL,
    revoked_reason TEXT NULL
        CONSTRAINT ck_auth_refresh_tokens_revoked_reason
        CHECK (revoked_reason IN ('LOGOUT', 'LOGOUT_ALL', 'REUSE_DETECTED', 'USER_DEACTIVATED', 'PASSWORD_CHANGED', 'ADMIN')),
    created_ip INET NULL,
    created_user_agent TEXT NULL
);

CREATE INDEX IF NOT EXISTS idx_auth_refresh_tokens_family_id
    ON auth.refresh_tokens (family_id);

CREATE INDEX IF NOT EXISTS idx_auth_refresh_tokens_user_active
    ON auth.refresh_tokens (user_id)
    WHERE revoked_at IS NULL;

CREATE INDEX IF NOT EXISTS idx_auth_refresh_tokens_expires_at
    ON auth.refresh_tokens (expires_at);

COMMIT;
