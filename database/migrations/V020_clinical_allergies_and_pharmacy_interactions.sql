-- =============================================================================
-- Migration: V020_clinical_allergies_and_pharmacy_interactions.sql
-- Description: Creates pharmacy.drug_interactions and clinical.allergies
--              for drug-drug and drug-allergy safety filtering (4.2)
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

-- 1. Create pharmacy.drug_interactions
CREATE TABLE IF NOT EXISTS pharmacy.drug_interactions (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    drug_a UUID NOT NULL REFERENCES pharmacy.medications(id) ON DELETE CASCADE,
    drug_b UUID NOT NULL REFERENCES pharmacy.medications(id) ON DELETE CASCADE,
    severity VARCHAR(30) NOT NULL DEFAULT 'moderate',
    mechanism TEXT NOT NULL,
    management TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_drug_interaction_distinct 
        CHECK (drug_a <> drug_b),
    CONSTRAINT chk_drug_interaction_severity 
        CHECK (severity IN ('mild', 'moderate', 'severe', 'contraindicated')),
    CONSTRAINT uq_drug_interactions_pair 
        UNIQUE (drug_a, drug_b)
);

-- Trigger for updated_at on pharmacy.drug_interactions
DROP TRIGGER IF EXISTS trg_pharmacy_drug_interactions_updated_at ON pharmacy.drug_interactions;
CREATE TRIGGER trg_pharmacy_drug_interactions_updated_at
    BEFORE UPDATE ON pharmacy.drug_interactions
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

-- 2. Create clinical.allergies
CREATE TABLE IF NOT EXISTS clinical.allergies (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE RESTRICT,
    allergen VARCHAR(150) NOT NULL,
    allergen_type VARCHAR(50) NOT NULL DEFAULT 'drug',
    severity VARCHAR(30) NOT NULL DEFAULT 'moderate',
    reaction TEXT,
    status VARCHAR(30) NOT NULL DEFAULT 'active',
    medication_id UUID REFERENCES pharmacy.medications(id) ON DELETE SET NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_allergy_severity 
        CHECK (severity IN ('mild', 'moderate', 'severe', 'life_threatening')),
    CONSTRAINT chk_allergy_type 
        CHECK (allergen_type IN ('drug', 'food', 'environmental', 'other')),
    CONSTRAINT chk_allergy_status 
        CHECK (status IN ('active', 'inactive', 'resolved'))
);

-- Trigger for updated_at on clinical.allergies
DROP TRIGGER IF EXISTS trg_clinical_allergies_updated_at ON clinical.allergies;
CREATE TRIGGER trg_clinical_allergies_updated_at
    BEFORE UPDATE ON clinical.allergies
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

COMMIT;
