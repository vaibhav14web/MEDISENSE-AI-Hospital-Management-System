-- =============================================================================
-- Migration: V030_seed_infectious_disease_surveillance.sql
-- Description: Bulk imports 164,433 CDPH epidemiological surveillance records
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

\copy clinical.infectious_disease_surveillance (id, disease, county, year, sex, cases, population, incidence_rate_per_100k, ci_lower_95, ci_upper_95, rate_reliability_flag, is_suppressed) FROM 'F:/AI_HMS_DATA/datasets/infectious_diseases_clean.csv' WITH (FORMAT csv, HEADER true);

COMMIT;
