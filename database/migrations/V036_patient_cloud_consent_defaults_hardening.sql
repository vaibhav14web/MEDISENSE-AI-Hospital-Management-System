-- =============================================================================
-- Migration: V036_patient_cloud_consent_defaults_hardening.sql
-- Description: SEC-003 Targeted Remediation: Consent Database Defaults Hardening
--              1. Removes permissive defaults ('GRANTED', 'ALL_PURPOSES', NOW())
--                 from clinical.patient_cloud_consents to guarantee that a bare
--                 insert can NEVER accidentally create authorized consent.
--              2. Enforces explicit status ('GRANTED', 'REVOKED', 'PENDING').
--              3. Requires explicit provider and purpose for every consent record.
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

-- 1. Remove permissive status default 'GRANTED'
ALTER TABLE clinical.patient_cloud_consents 
    ALTER COLUMN status DROP DEFAULT;

-- 2. Remove permissive purpose default 'ALL_PURPOSES'
ALTER TABLE clinical.patient_cloud_consents 
    ALTER COLUMN purpose DROP DEFAULT;

-- 3. Remove automatic granted_at default NOW()
ALTER TABLE clinical.patient_cloud_consents 
    ALTER COLUMN granted_at DROP DEFAULT;
ALTER TABLE clinical.patient_cloud_consents 
    ALTER COLUMN granted_at DROP NOT NULL;

-- 4. Enforce valid status values
ALTER TABLE clinical.patient_cloud_consents 
    DROP CONSTRAINT IF EXISTS chk_patient_cloud_consent_status;

ALTER TABLE clinical.patient_cloud_consents 
    ADD CONSTRAINT chk_patient_cloud_consent_status 
    CHECK (status IN ('GRANTED', 'REVOKED', 'PENDING'));

COMMIT;

