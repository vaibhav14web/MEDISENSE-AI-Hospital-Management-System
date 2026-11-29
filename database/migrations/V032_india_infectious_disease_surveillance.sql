-- =============================================================================
-- Migration: V032_india_infectious_disease_surveillance.sql
-- Description: Creates clinical.india_disease_surveillance table & bulk imports 8,250 MoHFW/IDSP records
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS clinical.india_disease_surveillance (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    disease VARCHAR(150) NOT NULL,
    state VARCHAR(100) NOT NULL,
    district VARCHAR(100) NOT NULL DEFAULT 'All Districts',
    year INTEGER NOT NULL,
    sex VARCHAR(20) NOT NULL,
    cases INTEGER NOT NULL DEFAULT 0,
    population BIGINT NOT NULL DEFAULT 0,
    incidence_rate_per_100k NUMERIC(10, 2),
    ci_lower_95 NUMERIC(10, 2),
    ci_upper_95 NUMERIC(10, 2),
    country VARCHAR(50) NOT NULL DEFAULT 'India',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_india_surveillance_year CHECK (year >= 2000 AND year <= 2050),
    CONSTRAINT chk_india_surveillance_cases CHECK (cases >= 0),
    CONSTRAINT chk_india_surveillance_population CHECK (population >= 0)
);

CREATE INDEX IF NOT EXISTS idx_india_surv_disease_state_year 
    ON clinical.india_disease_surveillance(disease, state, year);

CREATE INDEX IF NOT EXISTS idx_india_surv_state_year 
    ON clinical.india_disease_surveillance(state, year);

CREATE INDEX IF NOT EXISTS idx_india_surv_cases 
    ON clinical.india_disease_surveillance(disease, cases DESC);

CREATE INDEX IF NOT EXISTS idx_india_surv_rate 
    ON clinical.india_disease_surveillance(disease, incidence_rate_per_100k DESC);

\copy clinical.india_disease_surveillance (id, disease, state, district, year, sex, cases, population, incidence_rate_per_100k, ci_lower_95, ci_upper_95, country) FROM 'F:/AI_HMS_DATA/datasets/india_infectious_diseases_clean.csv' WITH (FORMAT csv, HEADER true);

COMMIT;
