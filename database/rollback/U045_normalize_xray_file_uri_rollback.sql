-- =============================================================================
-- Rollback: U045_normalize_xray_file_uri_rollback.sql
-- Description: Restores original imaging.medical_images.file_uri values from
--              imaging.medical_images_file_uri_backup_v045 and drops the
--              backup table created by V045_normalize_xray_file_uri.sql.
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

DO $$
BEGIN
    IF to_regclass('imaging.medical_images_file_uri_backup_v045') IS NOT NULL THEN
        UPDATE imaging.medical_images m
        SET file_uri = b.old_file_uri
        FROM imaging.medical_images_file_uri_backup_v045 b
        WHERE m.id = b.image_id
          AND m.file_uri = b.new_file_uri;
    END IF;
END $$;

DROP TABLE IF EXISTS imaging.medical_images_file_uri_backup_v045;

COMMIT;
