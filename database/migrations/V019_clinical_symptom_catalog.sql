-- =============================================================================
-- Migration: V019_clinical_symptom_catalog.sql
-- Description: Creates clinical.symptom_catalog and links clinical.symptoms via FK
--              to provide fixed feature vocabulary for Kaggle disease prediction model
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

-- 1. Create clinical.symptom_catalog
CREATE TABLE IF NOT EXISTS clinical.symptom_catalog (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    symptom_code VARCHAR(100) NOT NULL UNIQUE, -- Standardized feature identifier (e.g. 'chest_pain', 'itching')
    name VARCHAR(150) NOT NULL UNIQUE,         -- Display label (e.g. 'Chest Pain', 'Itching')
    category VARCHAR(100),                     -- Organ system / clinical category (e.g. 'Cardiovascular', 'Dermatology')
    description TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Add foreign key column on clinical.symptoms
ALTER TABLE clinical.symptoms
    ADD COLUMN IF NOT EXISTS symptom_catalog_id UUID REFERENCES clinical.symptom_catalog(id) ON DELETE SET NULL;

COMMIT;
