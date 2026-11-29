"""
backend/app/db/models/clinical.py
SQLAlchemy models for clinical schema:
patients, medical_records, triage_escalations, allergies, prescriptions,
prescription_safety_overrides, lab_results, diagnoses, vitals,
nurse_patient_assignments, and physician_orders.
"""
import uuid
from datetime import date, datetime
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    func
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from backend.app.db.session import Base


class Patient(Base):
    __tablename__ = "patients"
    __table_args__ = {"schema": "clinical"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="RESTRICT"), unique=True, nullable=False)
    date_of_birth = Column(Date, nullable=False)
    gender = Column(String(30), nullable=True)
    blood_group = Column(String(5), nullable=True)
    phone = Column(String(20), nullable=True)
    address = Column(Text, nullable=True)
    emergency_contact_name = Column(String(150), nullable=True)
    emergency_contact_phone = Column(String(20), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    user = relationship("User", back_populates="patient_profile")
    appointments = relationship("Appointment", back_populates="patient")
    medical_records = relationship("MedicalRecord", back_populates="patient")
    prescriptions = relationship("Prescription", back_populates="patient")
    allergies = relationship("Allergy", back_populates="patient")
    cloud_consents = relationship("PatientCloudConsent", back_populates="patient", cascade="all, delete-orphan")
    physician_orders = relationship("PhysicianOrder", back_populates="patient")


class MedicalRecord(Base):
    __tablename__ = "medical_records"
    __table_args__ = {"schema": "clinical"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("clinical.patients.id", ondelete="RESTRICT"), nullable=False)
    doctor_id = Column(UUID(as_uuid=True), ForeignKey("hospital.doctors.id", ondelete="RESTRICT"), nullable=False)
    appointment_id = Column(UUID(as_uuid=True), ForeignKey("hospital.appointments.id", ondelete="SET NULL"), nullable=True)
    visit_date = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    chief_complaint = Column(Text, nullable=False)
    clinical_notes = Column(Text, nullable=True)
    treatment_plan = Column(Text, nullable=True)
    status = Column(String(30), nullable=False, default="draft")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    patient = relationship("Patient", back_populates="medical_records")


class TriageEscalation(Base):
    __tablename__ = "triage_escalations"
    __table_args__ = {"schema": "clinical"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("clinical.patients.id", ondelete="RESTRICT"), nullable=False)
    chat_session_id = Column(UUID(as_uuid=True), nullable=True)
    triggered_by_rule = Column(String(150), nullable=False)
    urgency_level = Column(String(30), nullable=False)
    assigned_department_id = Column(UUID(as_uuid=True), ForeignKey("hospital.departments.id", ondelete="SET NULL"), nullable=True)
    acknowledged_by = Column(UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="SET NULL"), nullable=True)
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(30), nullable=False, default="unacknowledged")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    idempotency_key = Column(String(128), nullable=True)
    event_hash = Column(String(64), nullable=True)


class EmergencyCircuitBreakerLock(Base):
    __tablename__ = "emergency_circuit_breaker_locks"
    __table_args__ = {"schema": "clinical"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("clinical.patients.id", ondelete="CASCADE"), nullable=False)
    event_id = Column(UUID(as_uuid=True), nullable=False)
    reason = Column(String(255), nullable=False)
    persistence_failed = Column(Boolean, nullable=False, default=True)
    lifecycle_status = Column(String(32), nullable=False, default="PERSISTENCE_FAILED")
    worker_id = Column(String(128), nullable=True)
    metadata_ = Column("metadata", JSONB, nullable=True, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    acknowledged_by = Column(UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="SET NULL"), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    resolved_by = Column(UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="SET NULL"), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    requires_clinical_review = Column(Boolean, nullable=False, default=False)
    status = Column(String(32), nullable=False, default="active")


class Allergy(Base):
    __tablename__ = "allergies"
    __table_args__ = {"schema": "clinical"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("clinical.patients.id", ondelete="RESTRICT"), nullable=False)
    allergen = Column(String(150), nullable=False)
    allergen_type = Column(String(50), nullable=False, default="drug")
    severity = Column(String(30), nullable=False, default="moderate")
    reaction = Column(Text, nullable=True)
    status = Column(String(30), nullable=False, default="active")
    medication_id = Column(UUID(as_uuid=True), ForeignKey("pharmacy.medications.id", ondelete="SET NULL"), nullable=True)
    recorded_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    drug_class = Column(String(100), nullable=True)

    patient = relationship("Patient", back_populates="allergies")


class Prescription(Base):
    __tablename__ = "prescriptions"
    __table_args__ = {"schema": "clinical"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("clinical.patients.id", ondelete="RESTRICT"), nullable=False)
    doctor_id = Column(UUID(as_uuid=True), ForeignKey("hospital.doctors.id", ondelete="RESTRICT"), nullable=False)
    medical_record_id = Column(UUID(as_uuid=True), ForeignKey("clinical.medical_records.id", ondelete="SET NULL"), nullable=True)
    medication_id = Column(UUID(as_uuid=True), ForeignKey("pharmacy.medications.id", ondelete="RESTRICT"), nullable=False)
    dosage = Column(String(100), nullable=False)
    frequency = Column(String(100), nullable=False)
    route = Column(String(50), nullable=False, default="Oral")
    duration = Column(String(50), nullable=False)
    instructions = Column(Text, nullable=True)
    start_date = Column(Date, nullable=False, default=date.today)
    end_date = Column(Date, nullable=True)
    status = Column(String(30), nullable=False, default="active")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    patient = relationship("Patient", back_populates="prescriptions")


class PrescriptionSafetyOverride(Base):
    __tablename__ = "prescription_safety_overrides"
    __table_args__ = {"schema": "clinical"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    prescription_id = Column(UUID(as_uuid=True), ForeignKey("clinical.prescriptions.id", ondelete="RESTRICT"), nullable=False)
    doctor_id = Column(UUID(as_uuid=True), ForeignKey("hospital.doctors.id", ondelete="RESTRICT"), nullable=False)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("clinical.patients.id", ondelete="RESTRICT"), nullable=False)
    alert_type = Column(String(50), nullable=False)
    severity = Column(String(30), nullable=False)
    override_reason = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class LabResult(Base):
    __tablename__ = "lab_results"
    __table_args__ = {"schema": "clinical"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("clinical.patients.id", ondelete="RESTRICT"), nullable=False)
    medical_record_id = Column(UUID(as_uuid=True), ForeignKey("clinical.medical_records.id", ondelete="SET NULL"), nullable=True)
    test_name = Column(String(150), nullable=False)
    test_code = Column(String(50), nullable=True)
    result_value = Column(Text, nullable=False)
    numeric_value = Column(Numeric(12, 4), nullable=True)
    unit = Column(String(50), nullable=True)
    reference_range = Column(String(100), nullable=True)
    abnormal_flag = Column(Boolean, nullable=False, default=False)
    status = Column(String(30), nullable=False, default="completed")
    performed_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    performed_by = Column(UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class Diagnosis(Base):
    __tablename__ = "diagnoses"
    __table_args__ = {"schema": "clinical"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("clinical.patients.id", ondelete="RESTRICT"), nullable=False)
    medical_record_id = Column(UUID(as_uuid=True), ForeignKey("clinical.medical_records.id", ondelete="SET NULL"), nullable=True)
    diagnosis_code = Column(String(50), nullable=True)
    coding_system = Column(String(50), nullable=False, default="ICD-10")
    diagnosis_name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(30), nullable=False, default="active")
    diagnosed_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    diagnosed_by = Column(UUID(as_uuid=True), ForeignKey("hospital.doctors.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class Vital(Base):
    __tablename__ = "vitals"
    __table_args__ = {"schema": "clinical"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("clinical.patients.id", ondelete="RESTRICT"), nullable=False)
    medical_record_id = Column(UUID(as_uuid=True), ForeignKey("clinical.medical_records.id", ondelete="SET NULL"), nullable=True)
    temperature = Column(Numeric(4, 1), nullable=True)
    heart_rate = Column(Integer, nullable=True)
    respiratory_rate = Column(Integer, nullable=True)
    systolic_bp = Column(Integer, nullable=True)
    diastolic_bp = Column(Integer, nullable=True)
    oxygen_saturation = Column(Numeric(4, 1), nullable=True)
    weight = Column(Numeric(5, 2), nullable=True)
    height = Column(Numeric(5, 2), nullable=True)
    is_on_supplemental_o2 = Column(Boolean, nullable=False, default=False)
    consciousness_level = Column(String(10), nullable=False, default="A")
    spo2_scale = Column(SmallInteger, nullable=False, default=1)
    recorded_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class PatientCloudConsent(Base):
    __tablename__ = "patient_cloud_consents"
    __table_args__ = {"schema": "clinical"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("clinical.patients.id", ondelete="CASCADE"), nullable=False)
    provider = Column(String(50), nullable=False)
    purpose = Column(String(50), nullable=False)
    status = Column(String(20), nullable=False)
    consent_policy_version = Column(String(50), nullable=False, default="v1.0")
    granted_at = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    patient = relationship("Patient", back_populates="cloud_consents")


class NursePatientAssignment(Base):
    __tablename__ = "nurse_patient_assignments"
    __table_args__ = (
        CheckConstraint("shift_start < shift_end", name="ck_nurse_shift_temporal_order"),
        {"schema": "clinical"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nurse_user_id = Column(UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="RESTRICT"), nullable=False)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("clinical.patients.id", ondelete="CASCADE"), nullable=False)
    assignment_type = Column(String(50), nullable=False, default="WARD_OPD")
    is_active = Column(Boolean, nullable=False, default=True)
    shift_start = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    shift_end = Column(DateTime(timezone=True), nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class PhysicianOrder(Base):
    """
    CPOE Physician Order Entry:
    Clinical orders issued by attending doctors for execution by assigned nurses.
    """
    __tablename__ = "physician_orders"
    __table_args__ = {"schema": "clinical"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("clinical.patients.id", ondelete="RESTRICT"), nullable=False)
    doctor_id = Column(UUID(as_uuid=True), ForeignKey("hospital.doctors.id", ondelete="RESTRICT"), nullable=False)
    order_type = Column(String(32), nullable=False)
    order_code = Column(String(64), nullable=False)
    order_title = Column(String(255), nullable=False)
    clinical_instructions = Column(Text, nullable=True)
    urgency = Column(String(16), nullable=False, default="ROUTINE")
    status = Column(String(32), nullable=False, default="PENDING")
    assigned_nurse_id = Column(UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="SET NULL"), nullable=True)
    completed_by = Column(UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="SET NULL"), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    discontinued_by = Column(UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="SET NULL"), nullable=True)
    discontinued_at = Column(DateTime(timezone=True), nullable=True)
    discontinue_reason = Column(Text, nullable=True)
    result_record_type = Column(String(64), nullable=True)
    result_record_id = Column(UUID(as_uuid=True), nullable=True)
    idempotency_key = Column(String(128), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    patient = relationship("Patient", back_populates="physician_orders")
    doctor = relationship("Doctor")
    assigned_nurse = relationship("User", foreign_keys=[assigned_nurse_id])
    completed_by_user = relationship("User", foreign_keys=[completed_by])
    discontinued_by_user = relationship("User", foreign_keys=[discontinued_by])
