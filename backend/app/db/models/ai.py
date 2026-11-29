"""
backend/app/db/models/ai.py
SQLAlchemy models for ai schema:
clinical_security_audit_logs.
"""
import uuid
from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    String,
    Text,
    func
)
from sqlalchemy.dialects.postgresql import UUID
from backend.app.db.session import Base


class ClinicalSecurityAuditLog(Base):
    __tablename__ = "clinical_security_audit_logs"
    __table_args__ = {"schema": "ai"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_user_id = Column(UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="RESTRICT"), nullable=False)
    actor_role = Column(String(50), nullable=False)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("clinical.patients.id", ondelete="RESTRICT"), nullable=True)
    action_category = Column(String(50), nullable=False)  # 'EHR_READ', 'BREAK_GLASS_READ', 'DIAGNOSIS_SIGN_OFF', 'RX_COMMIT', 'RX_OVERRIDE'
    resource_table = Column(String(100), nullable=False)
    resource_id = Column(UUID(as_uuid=True), nullable=True)
    justification = Column(Text, nullable=True)  # >= 15 chars for break glass, >= 20 chars for Rx override
    ip_address = Column(String(45), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

