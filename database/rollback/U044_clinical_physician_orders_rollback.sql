-- database/rollback/U044_clinical_physician_orders_rollback.sql
-- Rollback for V044_clinical_physician_orders.sql

DROP TABLE IF EXISTS clinical.physician_orders CASCADE;
