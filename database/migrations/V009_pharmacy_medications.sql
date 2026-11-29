-- =============================================================================
-- Migration: V009_pharmacy_medications.sql
-- Description: Creates pharmacy.medications formulary master table
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS pharmacy.medications (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    name VARCHAR(150) NOT NULL,
    generic_name VARCHAR(150) NOT NULL,
    brand_name VARCHAR(150),
    form VARCHAR(50) NOT NULL,
    strength VARCHAR(50) NOT NULL,
    manufacturer VARCHAR(150),
    description TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- updated_at trigger
DROP TRIGGER IF EXISTS trg_pharmacy_medications_updated_at ON pharmacy.medications;
CREATE TRIGGER trg_pharmacy_medications_updated_at
    BEFORE UPDATE ON pharmacy.medications
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

COMMIT;
