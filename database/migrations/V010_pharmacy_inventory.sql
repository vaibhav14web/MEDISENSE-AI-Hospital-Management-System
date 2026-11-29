-- =============================================================================
-- Migration: V010_pharmacy_inventory.sql
-- Description: Creates pharmacy.medication_inventory tracking batches & quantities
-- Engine: PostgreSQL 18
-- UUID Generator: uuidv4()
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS pharmacy.medication_inventory (
    id UUID PRIMARY KEY DEFAULT uuidv4(),
    medication_id UUID NOT NULL REFERENCES pharmacy.medications(id) ON DELETE RESTRICT,
    batch_number VARCHAR(100) NOT NULL,
    quantity INTEGER NOT NULL,
    unit VARCHAR(50) NOT NULL DEFAULT 'units',
    expiry_date DATE NOT NULL,
    received_date DATE NOT NULL DEFAULT CURRENT_DATE,
    supplier VARCHAR(150),
    reorder_threshold INTEGER NOT NULL DEFAULT 10,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_inventory_quantity 
        CHECK (quantity >= 0),
    CONSTRAINT chk_inventory_reorder_threshold 
        CHECK (reorder_threshold >= 0),
    CONSTRAINT chk_inventory_dates 
        CHECK (expiry_date >= received_date),
    CONSTRAINT uq_medication_batch 
        UNIQUE (medication_id, batch_number)
);

-- updated_at trigger
DROP TRIGGER IF EXISTS trg_pharmacy_medication_inventory_updated_at ON pharmacy.medication_inventory;
CREATE TRIGGER trg_pharmacy_medication_inventory_updated_at
    BEFORE UPDATE ON pharmacy.medication_inventory
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

COMMIT;
