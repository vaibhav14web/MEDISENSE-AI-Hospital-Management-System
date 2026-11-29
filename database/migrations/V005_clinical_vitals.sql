-- =============================================================================
-- Migration: V005_clinical_vitals.sql
-- Description: Creates clinical.vitals table with calculated BMI and physiological checks
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS clinical.vitals (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE RESTRICT,
    medical_record_id UUID REFERENCES clinical.medical_records(id) ON DELETE SET NULL,
    temperature NUMERIC(4, 1),
    heart_rate INTEGER,
    respiratory_rate INTEGER,
    systolic_bp INTEGER,
    diastolic_bp INTEGER,
    oxygen_saturation NUMERIC(4, 1),
    weight NUMERIC(5, 2),
    height NUMERIC(5, 2),
    bmi NUMERIC(4, 1) GENERATED ALWAYS AS (
        CASE 
            WHEN height > 0 AND weight > 0 
            THEN ROUND((weight / ((height / 100.0) * (height / 100.0)))::numeric, 1)
            ELSE NULL 
        END
    ) STORED,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    recorded_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Broad, safe physiological sanity checks
    CONSTRAINT chk_vitals_temperature 
        CHECK (temperature IS NULL OR (temperature >= 25.0 AND temperature <= 45.0)),
    CONSTRAINT chk_vitals_heart_rate 
        CHECK (heart_rate IS NULL OR (heart_rate >= 20 AND heart_rate <= 300)),
    CONSTRAINT chk_vitals_respiratory_rate 
        CHECK (respiratory_rate IS NULL OR (respiratory_rate >= 5 AND respiratory_rate <= 80)),
    CONSTRAINT chk_vitals_systolic_bp 
        CHECK (systolic_bp IS NULL OR (systolic_bp >= 40 AND systolic_bp <= 300)),
    CONSTRAINT chk_vitals_diastolic_bp 
        CHECK (diastolic_bp IS NULL OR (diastolic_bp >= 20 AND diastolic_bp <= 200)),
    CONSTRAINT chk_vitals_bp_consistency 
        CHECK (systolic_bp IS NULL OR diastolic_bp IS NULL OR systolic_bp > diastolic_bp),
    CONSTRAINT chk_vitals_oxygen_saturation 
        CHECK (oxygen_saturation IS NULL OR (oxygen_saturation >= 50.0 AND oxygen_saturation <= 100.0)),
    CONSTRAINT chk_vitals_weight 
        CHECK (weight IS NULL OR (weight >= 0.5 AND weight <= 500.0)),
    CONSTRAINT chk_vitals_height 
        CHECK (height IS NULL OR (height >= 20.0 AND height <= 260.0))
);

COMMIT;
