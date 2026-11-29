-- =============================================================================
-- Migration: V012_imaging_medical_images.sql
-- Description: Creates imaging.medical_images metadata registry with URI pointers
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS imaging.medical_images (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE RESTRICT,
    medical_record_id UUID REFERENCES clinical.medical_records(id) ON DELETE SET NULL,
    image_type VARCHAR(50) NOT NULL,
    modality VARCHAR(30) NOT NULL,
    file_uri VARCHAR(1024) NOT NULL,
    file_format VARCHAR(30) NOT NULL,
    file_size_bytes BIGINT,
    body_part VARCHAR(100) NOT NULL,
    study_date TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    uploaded_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'available',
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_image_file_size 
        CHECK (file_size_bytes IS NULL OR file_size_bytes > 0),
    CONSTRAINT chk_image_status 
        CHECK (status IN ('pending', 'available', 'archived', 'failed'))
);

-- updated_at trigger
DROP TRIGGER IF EXISTS trg_imaging_medical_images_updated_at ON imaging.medical_images;
CREATE TRIGGER trg_imaging_medical_images_updated_at
    BEFORE UPDATE ON imaging.medical_images
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

COMMIT;
