"""
Authentication package for AI-HMS
"""
from backend.app.auth.auth_router import router as auth_router
from backend.app.auth.dependencies import (
    get_current_user,
    get_current_patient_id,
    get_current_doctor,
    check_clinician_care_scope,
    check_clinician_patient_care_scope,
    validate_break_glass_justification,
    calculate_shannon_entropy,
    require_role
)

__all__ = [
    "auth_router",
    "get_current_user",
    "get_current_patient_id",
    "get_current_doctor",
    "check_clinician_care_scope",
    "check_clinician_patient_care_scope",
    "validate_break_glass_justification",
    "calculate_shannon_entropy",
    "require_role"
]

