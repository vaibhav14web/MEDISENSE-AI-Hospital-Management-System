-- =============================================================================
-- Migration: V031_register_infectious_disease_model.sql
-- Description: Registers the XGBoost Epidemiological Outbreak Forecaster into ai.ai_model_versions
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

INSERT INTO ai.ai_model_versions (
    id,
    model_name,
    model_type,
    version,
    framework,
    task,
    dataset_reference,
    metrics,
    artifact_uri,
    status
) VALUES (
    'ea010101-0000-4000-8000-000000000004',
    'Epidemiological Pathogen Outbreak Forecaster',
    'Time-Series Tabular Gradient Boosting',
    'v1.0.0',
    'XGBoost',
    'Infectious Disease Incidence & Outbreak Prediction',
    'CDPH Infectious Diseases Surveillance (2001-2019, 164k records)',
    '{"mae": 2.9143, "rmse": 26.0476, "r2_score": 0.9831}'::jsonb,
    'apps/infectious_disease/artifacts/xgboost_outbreak_model.json',
    'active'
) ON CONFLICT (id) DO NOTHING;

COMMIT;
