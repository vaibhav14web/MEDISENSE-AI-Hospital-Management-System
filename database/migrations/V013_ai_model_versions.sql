-- =============================================================================
-- Migration: V013_ai_model_versions.sql
-- Description: Creates ai.ai_model_versions model registry table
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS ai.ai_model_versions (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    model_name VARCHAR(150) NOT NULL,
    model_type VARCHAR(100) NOT NULL,
    version VARCHAR(50) NOT NULL,
    framework VARCHAR(100) NOT NULL,
    task VARCHAR(150) NOT NULL,
    dataset_reference VARCHAR(255),
    metrics JSONB DEFAULT '{}'::jsonb,
    artifact_uri VARCHAR(1024),
    parameters JSONB DEFAULT '{}'::jsonb,
    status VARCHAR(30) NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_ai_model_name_version 
        UNIQUE (model_name, version),
    CONSTRAINT chk_ai_model_status 
        CHECK (status IN ('development', 'staging', 'active', 'deprecated', 'retired'))
);

-- updated_at trigger
DROP TRIGGER IF EXISTS trg_ai_model_versions_updated_at ON ai.ai_model_versions;
CREATE TRIGGER trg_ai_model_versions_updated_at
    BEFORE UPDATE ON ai.ai_model_versions
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

COMMIT;
