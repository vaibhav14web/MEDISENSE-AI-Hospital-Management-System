-- =============================================================================
-- Migration: V034_security_account_hardening.sql
-- Description: Targeted security hardening for non-interactive benchmark accounts.
--              1. Explicitly identifies synthetic demo & benchmark accounts via
--                 verified cohort patterns, seed identifiers, and placeholder markers.
--              2. Marks identified non-interactive synthetic accounts as inactive.
--              3. Replaces placeholder synthetic hash markers with disabled tokens.
--              4. DOES NOT rely on broad hash-length heuristics (e.g. length != 60).
--              5. Fully idempotent; preserves legitimate active and inactive accounts.
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

-- Explicitly identify and deactivate known non-interactive synthetic benchmark accounts:
-- 1. Ephemeral test vignette accounts generated during clinical safety evaluations
-- 2. Synthea benchmark patient cohort seeded in migration V025
-- 3. Persona demonstration accounts seeded with synthetic markers in migration V017
UPDATE auth.users
SET is_active = FALSE,
    password_hash = '!DISABLED_NON_INTERACTIVE_SYNTHETIC!'
WHERE (
    -- Category A: Explicit non-interactive synthetic hash signatures
    password_hash LIKE '$2a$12$synthetic%'
    OR password_hash = 'hash'
)
OR (
    -- Category B: Verified non-interactive synthetic account identifiers
    email LIKE 'test_vignette_%@hospital.com'
    OR email = 'unassigned.demo@hospital.com'
    OR (email LIKE '%@example.org' AND (password_hash LIKE '$2a$12$synthetic%' OR password_hash = '!DISABLED_NON_INTERACTIVE_SYNTHETIC!'))
    OR email IN (
        'doctor.patel@example.com',
        'nurse.ananya@example.com',
        'patient.sunita@example.com'
    )
);

COMMIT;

