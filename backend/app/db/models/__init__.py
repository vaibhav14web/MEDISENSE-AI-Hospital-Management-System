"""
backend/app/db/models/__init__.py
Exports all SQLAlchemy models across domain schemas.
"""
from backend.app.db.models.auth import Role, User
from backend.app.db.models.hospital import Department, Doctor, Appointment
from backend.app.db.models.clinical import (
    Patient,
    MedicalRecord,
    TriageEscalation,
    Allergy,
    Prescription,
    PrescriptionSafetyOverride,
    LabResult,
    Diagnosis,
    Vital,
    PatientCloudConsent,
    NursePatientAssignment
)
from backend.app.db.models.pharmacy import (
    Medication,
    DrugInteraction,
    DrugContraindication
)
from backend.app.db.models.ai import ClinicalSecurityAuditLog

__all__ = [
    "Role",
    "User",
    "Department",
    "Doctor",
    "Appointment",
    "Patient",
    "MedicalRecord",
    "TriageEscalation",
    "Allergy",
    "Prescription",
    "PrescriptionSafetyOverride",
    "LabResult",
    "Diagnosis",
    "Vital",
    "PatientCloudConsent",
    "NursePatientAssignment",
    "Medication",
    "DrugInteraction",
    "DrugContraindication",
    "ClinicalSecurityAuditLog"
]

