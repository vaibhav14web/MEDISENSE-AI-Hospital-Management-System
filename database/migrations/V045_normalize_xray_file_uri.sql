-- =============================================================================
-- Migration: V045_normalize_xray_file_uri.sql
-- Description: Normalizes legacy absolute imaging.medical_images.file_uri values
--              that provably reside under <IMAGE_UPLOADS_DIR>/xrays/ to the
--              canonical relative 'uploads/xrays/<relative_path>' format,
--              preserving rollback mappings in an immutable backup table.
-- Engine: PostgreSQL 18
-- Notes:
--   * REQUIRED runtime setting (no hardcoded default):
--       SET ai_hms.image_uploads_dir = '/path/to/uploads';
--   * If ai_hms.image_uploads_dir is missing or empty AND any row in
--     imaging.medical_images has an absolute-looking file_uri (drive letter or
--     leading '/'), this migration raises an exception and aborts. If no such
--     rows exist, it emits a NOTICE and performs a no-op.
--   * Prefix matching uses exact normalized comparison
--     (left(lower(norm_uri), length(prefix)) = prefix) instead of LIKE so
--     wildcard characters such as '_' and '%' are matched literally.
--   * Rows outside <IMAGE_UPLOADS_DIR>/xrays/ (e.g., documents/, s3://, etc.)
--     or containing '..' or '.' segments are left strictly unchanged.
-- =============================================================================

-- DRY-RUN INSPECTION QUERY (read-only; run after setting ai_hms.image_uploads_dir):
/*
WITH cfg AS (
    SELECT CASE
        WHEN NULLIF(btrim(current_setting('ai_hms.image_uploads_dir', true)), '') IS NOT NULL
        THEN rtrim(
            lower(replace(btrim(current_setting('ai_hms.image_uploads_dir', true)), '\', '/')),
            '/'
        ) || '/xrays/'
        ELSE NULL
    END AS xrays_prefix
),
base AS (
    SELECT
        m.id,
        m.file_uri,
        replace(m.file_uri, '\', '/') AS norm_uri,
        cfg.xrays_prefix
    FROM imaging.medical_images m
    CROSS JOIN cfg
),
classified AS (
    SELECT
        b.id,
        b.file_uri,
        b.norm_uri,
        b.xrays_prefix,
        CASE
            WHEN b.xrays_prefix IS NOT NULL
                 AND (b.file_uri ~ '^[A-Za-z]:[/\\]' OR left(b.file_uri, 1) = '/')
                 AND left(lower(b.norm_uri), length(b.xrays_prefix)) = b.xrays_prefix
                 AND length(substr(b.norm_uri, length(b.xrays_prefix) + 1)) > 0
                 AND left(substr(b.norm_uri, length(b.xrays_prefix) + 1), 1) <> '/'
                 AND position('/../' in ('/' || substr(b.norm_uri, length(b.xrays_prefix) + 1) || '/')) = 0
                 AND position('/./' in ('/' || substr(b.norm_uri, length(b.xrays_prefix) + 1) || '/')) = 0
                 AND strpos(substr(b.norm_uri, length(b.xrays_prefix) + 1), ':') = 0
            THEN 'WOULD_NORMALIZE'
            WHEN left(b.norm_uri, length('uploads/xrays/')) = 'uploads/xrays/'
                 OR left(b.norm_uri, length('datasets/')) = 'datasets/'
            THEN 'ALREADY_RELATIVE_VALID'
            ELSE 'CANNOT_NORMALIZE_UNCHANGED'
        END AS disposition
    FROM base b
)
SELECT
    COUNT(*) FILTER (WHERE disposition = 'WOULD_NORMALIZE') AS rows_would_change,
    COUNT(*) FILTER (WHERE disposition = 'CANNOT_NORMALIZE_UNCHANGED') AS rows_cannot_be_normalized,
    COUNT(*) FILTER (WHERE disposition = 'ALREADY_RELATIVE_VALID') AS rows_already_relative,
    COUNT(*) AS total_rows
FROM classified;
*/

BEGIN;

DO $$
DECLARE
    v_uploads_dir TEXT := NULLIF(btrim(current_setting('ai_hms.image_uploads_dir', true)), '');
    v_has_absolute BOOLEAN;
    v_prefix TEXT;
BEGIN
    IF v_uploads_dir IS NULL THEN
        SELECT EXISTS (
            SELECT 1
            FROM imaging.medical_images
            WHERE file_uri ~ '^[A-Za-z]:[/\\]' OR left(file_uri, 1) = '/'
        ) INTO v_has_absolute;

        IF v_has_absolute THEN
            RAISE EXCEPTION 'ai_hms.image_uploads_dir is required because imaging.medical_images contains absolute file_uri rows';
        ELSE
            RAISE NOTICE 'ai_hms.image_uploads_dir is unset/empty and no absolute file_uri rows exist; skipping V045 (no-op).';
            RETURN;
        END IF;
    END IF;

    v_prefix := rtrim(lower(replace(v_uploads_dir, '\', '/')), '/') || '/xrays/';

    CREATE TABLE IF NOT EXISTS imaging.medical_images_file_uri_backup_v045 (
        image_id UUID PRIMARY KEY REFERENCES imaging.medical_images(id) ON DELETE CASCADE,
        old_file_uri VARCHAR(1024) NOT NULL,
        new_file_uri VARCHAR(1024) NOT NULL,
        migrated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );

    WITH base AS (
        SELECT
            m.id,
            m.file_uri,
            replace(m.file_uri, '\', '/') AS norm_uri
        FROM imaging.medical_images m
    ),
    candidates AS (
        SELECT
            b.id AS image_id,
            b.file_uri AS old_file_uri,
            'uploads/xrays/' || substr(b.norm_uri, length(v_prefix) + 1) AS new_file_uri
        FROM base b
        WHERE (b.file_uri ~ '^[A-Za-z]:[/\\]' OR left(b.file_uri, 1) = '/')
          AND left(lower(b.norm_uri), length(v_prefix)) = v_prefix
          AND length(substr(b.norm_uri, length(v_prefix) + 1)) > 0
          AND left(substr(b.norm_uri, length(v_prefix) + 1), 1) <> '/'
          AND position('/../' in ('/' || substr(b.norm_uri, length(v_prefix) + 1) || '/')) = 0
          AND position('/./' in ('/' || substr(b.norm_uri, length(v_prefix) + 1) || '/')) = 0
          AND strpos(substr(b.norm_uri, length(v_prefix) + 1), ':') = 0
    ),
    inserted_backup AS (
        INSERT INTO imaging.medical_images_file_uri_backup_v045 (image_id, old_file_uri, new_file_uri)
        SELECT image_id, old_file_uri, new_file_uri
        FROM candidates
        ON CONFLICT (image_id) DO NOTHING
        RETURNING image_id, new_file_uri
    )
    UPDATE imaging.medical_images m
    SET file_uri = b.new_file_uri
    FROM inserted_backup b
    WHERE m.id = b.image_id;
END $$;

COMMIT;
