-- =============================================================================
-- Migration: V029_clinical_infectious_disease_surveillance.sql
-- Description: Creates clinical.infectious_disease_surveillance table and indexes
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS clinical.infectious_disease_surveillance (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    disease VARCHAR(150) NOT NULL,
    county VARCHAR(100) NOT NULL,
    year INTEGER NOT NULL,
    sex VARCHAR(20) NOT NULL,
    cases INTEGER NOT NULL DEFAULT 0,
    population BIGINT NOT NULL DEFAULT 0,
    incidence_rate_per_100k NUMERIC(10, 4),
    ci_lower_95 NUMERIC(10, 4),
    ci_upper_95 NUMERIC(10, 4),
    rate_reliability_flag BOOLEAN NOT NULL DEFAULT FALSE,
    is_suppressed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_surveillance_year CHECK (year >= 1990 AND year <= 2100),
    CONSTRAINT chk_surveillance_cases CHECK (cases >= 0),
    CONSTRAINT chk_surveillance_population CHECK (population >= 0)
);

-- Performance and analytical indexes for epidemiological surveillance
CREATE INDEX IF NOT EXISTS idx_surveillance_disease_year 
    ON clinical.infectious_disease_surveillance(disease, year, county);

CREATE INDEX IF NOT EXISTS idx_surveillance_county_year 
    ON clinical.infectious_disease_surveillance(county, year);

CREATE INDEX IF NOT EXISTS idx_surveillance_high_cases 
    ON clinical.infectious_disease_surveillance(disease, cases DESC);

CREATE INDEX IF NOT EXISTS idx_surveillance_rate 
    ON clinical.infectious_disease_surveillance(disease, incidence_rate_per_100k DESC) 
    WHERE incidence_rate_per_100k IS NOT NULL;

COMMIT;
