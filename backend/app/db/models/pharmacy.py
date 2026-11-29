"""
backend/app/db/models/pharmacy.py
SQLAlchemy models for pharmacy schema:
medications, drug_interactions, drug_contraindications.
"""
import uuid
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func
)
from sqlalchemy.dialects.postgresql import UUID
from backend.app.db.session import Base


class Medication(Base):
    __tablename__ = "medications"
    __table_args__ = {"schema": "pharmacy"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(150), nullable=False)
    generic_name = Column(String(150), nullable=False)
    brand_name = Column(String(150), nullable=True)
    form = Column(String(50), nullable=False)
    strength = Column(String(50), nullable=False)
    manufacturer = Column(String(150), nullable=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    atc_code = Column(String(20), nullable=True)
    drug_class = Column(String(100), nullable=True)
    max_daily_dose_mg = Column(Numeric(10, 2), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class DrugInteraction(Base):
    __tablename__ = "drug_interactions"
    __table_args__ = (
        UniqueConstraint("drug_a", "drug_b", name="uq_drug_interactions_pair"),
        {"schema": "pharmacy"}
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    drug_a = Column(UUID(as_uuid=True), ForeignKey("pharmacy.medications.id", ondelete="CASCADE"), nullable=False)
    drug_b = Column(UUID(as_uuid=True), ForeignKey("pharmacy.medications.id", ondelete="CASCADE"), nullable=False)
    severity = Column(String(30), nullable=False, default="moderate")
    mechanism = Column(Text, nullable=False)
    management = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class DrugContraindication(Base):
    __tablename__ = "drug_contraindications"
    __table_args__ = {"schema": "pharmacy"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    medication_id = Column(UUID(as_uuid=True), ForeignKey("pharmacy.medications.id", ondelete="CASCADE"), nullable=True)
    drug_class = Column(String(100), nullable=True)
    rule_type = Column(String(30), nullable=False)  # 'diagnosis_icd10', 'lab_threshold', 'renal_hepatic'
    icd10_prefix = Column(String(20), nullable=True)
    lab_test_code = Column(String(50), nullable=True)
    operator = Column(String(10), nullable=True)
    threshold_value = Column(Numeric(12, 4), nullable=True)
    threshold_unit = Column(String(50), nullable=True)
    severity = Column(String(30), nullable=False, default="contraindicated")
    clinical_rationale = Column(Text, nullable=False)
    management_recommendation = Column(Text, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

