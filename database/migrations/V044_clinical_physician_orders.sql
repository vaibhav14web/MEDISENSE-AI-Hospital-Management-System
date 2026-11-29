-- database/migrations/V044_clinical_physician_orders.sql
-- Closed-Loop Computerized Physician Order Entry (CPOE) and Nursing Interoperability

CREATE TABLE IF NOT EXISTS clinical.physician_orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES clinical.patients(id) ON DELETE RESTRICT,
    doctor_id UUID NOT NULL REFERENCES hospital.doctors(id) ON DELETE RESTRICT,
    order_type VARCHAR(32) NOT NULL,
    order_code VARCHAR(64) NOT NULL,
    order_title VARCHAR(255) NOT NULL,
    clinical_instructions TEXT,
    urgency VARCHAR(16) NOT NULL DEFAULT 'ROUTINE',
    status VARCHAR(32) NOT NULL DEFAULT 'PENDING',
    assigned_nurse_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    completed_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    completed_at TIMESTAMPTZ,
    discontinued_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    discontinued_at TIMESTAMPTZ,
    discontinue_reason TEXT,
    result_record_type VARCHAR(64),
    result_record_id UUID,
    idempotency_key VARCHAR(128),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Type, Urgency, Status and Polymorphic Result Checks
    CONSTRAINT ck_physician_orders_type 
        CHECK (order_type IN ('LAB_TEST', 'IMAGING', 'NURSING_CARE')),
    CONSTRAINT ck_physician_orders_urgency 
        CHECK (urgency IN ('STAT', 'URGENT', 'ROUTINE')),
    CONSTRAINT ck_physician_orders_status 
        CHECK (status IN ('PENDING', 'IN_PROGRESS', 'COMPLETED', 'DISCONTINUED')),
    CONSTRAINT ck_physician_orders_result_type 
        CHECK (result_record_type IS NULL OR result_record_type IN ('clinical.lab_results', 'clinical.vitals', 'imaging.medical_images')),

    -- State Integrity Constraints
    CONSTRAINT ck_physician_orders_completion_integrity 
        CHECK (
            (status = 'COMPLETED' AND completed_by IS NOT NULL AND completed_at IS NOT NULL) OR
            (status != 'COMPLETED')
        ),
    CONSTRAINT ck_physician_orders_discontinue_integrity 
        CHECK (
            (status = 'DISCONTINUED' AND discontinue_reason IS NOT NULL) OR
            (status != 'DISCONTINUED')
        ),
    
    -- Idempotency per Doctor
    CONSTRAINT uq_physician_orders_doctor_idempotency 
        UNIQUE (doctor_id, idempotency_key)
);

-- Performance Indexes
CREATE INDEX IF NOT EXISTS idx_physician_orders_patient_status 
ON clinical.physician_orders (patient_id, status);

CREATE INDEX IF NOT EXISTS idx_physician_orders_doctor_status 
ON clinical.physician_orders (doctor_id, status);

CREATE INDEX IF NOT EXISTS idx_physician_orders_nurse_queue 
ON clinical.physician_orders (status, urgency, created_at ASC);

CREATE INDEX IF NOT EXISTS idx_physician_orders_created 
ON clinical.physician_orders (created_at DESC);
