"""
backend/app/auth/dependencies.py
FastAPI dependencies for JWT authentication, RBAC, BOLA patient self-scoping,
and clinician care-scope validation with break-glass audit logging.
"""
from datetime import date
import logging
import math
import re
from collections import Counter
from typing import List, Optional, Tuple, Union
from uuid import UUID
from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth.jwt_handler import decode_access_token, decode_token
from backend.app.auth.schemas import CareScopeContext, CurrentUser
from backend.app.db.models.ai import ClinicalSecurityAuditLog
from backend.app.db.models.auth import Role, User
from backend.app.db.models.clinical import MedicalRecord, Patient, TriageEscalation, NursePatientAssignment
from backend.app.db.models.hospital import Appointment, Doctor
from backend.app.db.session import get_db

logger = logging.getLogger("ai_hms.auth.dependencies")

http_bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: Optional[Union[HTTPAuthorizationCredentials, str]] = Depends(http_bearer_scheme),
    db: AsyncSession = Depends(get_db)
) -> CurrentUser:
    """
    Extracts Bearer token from Authorization header (HTTPBearer) or access_token cookie,
    verifies signature & expiry, and returns strongly-typed CurrentUser object.
    """
    if isinstance(credentials, HTTPAuthorizationCredentials):
        raw_token = credentials.credentials
    elif isinstance(credentials, str):
        raw_token = credentials
    else:
        raw_token = None

    if not raw_token:
        # Check fallback cookie
        raw_token = request.cookies.get("access_token")

    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="NOT_AUTHENTICATED",
            headers={"WWW-Authenticate": "Bearer"}
        )

    payload = decode_access_token(raw_token)
    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="INVALID_TOKEN_TYPE: Expected access token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    user_id_str = payload.get("sub")
    if not user_id_str:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="INVALID_TOKEN_CLAIMS: Missing sub",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:
        user_uuid = UUID(user_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="INVALID_TOKEN_CLAIMS: Malformed UUID",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Fast indexed lookup joining role, patient, and doctor
    query = (
        select(
            User.id,
            User.email,
            User.first_name,
            User.last_name,
            Role.name.label("role"),
            User.is_active,
            Patient.id.label("patient_id"),
            Doctor.id.label("doctor_id")
        )
        .join(Role, User.role_id == Role.id)
        .outerjoin(Patient, Patient.user_id == User.id)
        .outerjoin(Doctor, Doctor.user_id == User.id)
        .where(User.id == user_uuid)
    )
    result = await db.execute(query)
    user_row = result.first()

    if not user_row:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="USER_NOT_FOUND",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not user_row.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="ACCOUNT_INACTIVE",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return CurrentUser(
        id=user_row.id,
        email=user_row.email,
        first_name=user_row.first_name,
        last_name=user_row.last_name,
        role=user_row.role,
        patient_id=user_row.patient_id,
        doctor_id=user_row.doctor_id,
        is_active=user_row.is_active
    )


def calculate_shannon_entropy(text: str) -> float:
    r"""
    Calculates the Shannon entropy H(X) in bits per character:
    H(X) = - \sum_{i=1}^{n} P(x_i) \log_2 P(x_i)
    """
    if not text:
        return 0.0
    counts = Counter(text)
    total = len(text)
    return -sum((count / total) * math.log2(count / total) for count in counts.values())


def validate_break_glass_justification(reason: Optional[str]) -> Tuple[bool, str]:
    """
    Hardened Break-Glass Policy Validator (Requirement 6):
    1. Rejects None, empty, or whitespace-only justifications.
    2. Rejects justifications with length < 15 characters.
    3. Rejects low unique character diversity (< 6 unique characters).
    4. Calculates Shannon entropy H(X) and rejects low entropy (< 2.5 bits/char).
    5. Rejects repetitive / boilerplate token strings (e.g. 'test test test', 'break glass break glass').
    6. Rejects obvious placeholder / meaningless words ('asdf', 'qwerty', etc.).
    7. Ensures multi-word clinical meaning (at least 2 words of >=2 chars; distinct tokens limit).

    NOTE: Text heuristics verify lexical diversity and format conformance; they cannot
    independently establish the factual veracity of real-world clinical claims.
    """
    if not reason:
        return False, "EMPTY_JUSTIFICATION"

    cleaned = reason.strip()
    if len(cleaned) < 15:
        return False, "JUSTIFICATION_TOO_SHORT_MIN_15_CHARS"

    # Reject low unique character diversity
    unique_chars = set(cleaned.lower().replace(" ", ""))
    if len(unique_chars) < 6:
        return False, "INSUFFICIENT_CHARACTER_DIVERSITY"

    # Calculate actual Shannon entropy in bits per character
    shannon_entropy = calculate_shannon_entropy(cleaned.lower().replace(" ", ""))
    if shannon_entropy < 2.5:
        return False, "INSUFFICIENT_SHANNON_ENTROPY"

    words = [w.lower() for w in re.split(r"\s+", cleaned) if len(w) >= 2]
    if len(words) < 2:
        return False, "INSUFFICIENT_WORD_COUNT"

    unique_words = set(words)
    if len(unique_words) < 2 or (len(words) >= 4 and len(unique_words) < 3):
        return False, "REPETITIVE_WORD_TOKENS"

    # Reject obvious meaningless boilerplate sequences
    normalized = " ".join(words)
    forbidden_sequences = [
        "test test test",
        "break glass break glass",
        "justification justification",
        "asdf",
        "qwerty",
        "placeholder justification",
    ]
    for bad in forbidden_sequences:
        if bad in normalized:
            return False, "MEANINGLESS_PLACEHOLDER_JUSTIFICATION"

    return True, cleaned


async def check_clinician_patient_care_scope(
    patient_id: UUID,
    current_user: CurrentUser,
    db: AsyncSession,
    break_glass_reason: Optional[str] = None,
) -> Tuple[bool, bool]:
    """
    Validates whether current_user (DOCTOR or NURSE) has an active, legitimate care scope
    over patient_id:
    - DOCTOR: Active scheduled appointment (status in scheduled/confirmed/in_progress/arrived;
      not cancelled/completed/no_show) OR active clinical encounter (MedicalRecord status in
      draft/in_progress/active/admitted; historical/completed encounters do NOT grant access).
    - NURSE: Authoritative nurse-to-patient assignment in clinical.nurse_patient_assignments
      (nurse_user_id == current_user.id, is_active == True, shift_start <= CURRENT_TIMESTAMP,
      and shift_end > CURRENT_TIMESTAMP). Fails closed if assignment cannot be established.
    - Out of scope: Permitted only for DOCTOR/NURSE if a meaningful clinical break_glass_reason
      is validated and recorded.

    Returns:
        (in_scope: bool, is_break_glass: bool)
    """
    if current_user.role == "DOCTOR":
        if not current_user.doctor_id:
            return False, False

        # 1. Active scheduled appointments
        # Must NOT be cancelled, completed, or no-show
        appt_query = select(Appointment.id).where(
            Appointment.doctor_id == current_user.doctor_id,
            Appointment.patient_id == patient_id,
            Appointment.status.in_(["scheduled", "confirmed", "in_progress", "arrived"]),
        ).limit(1)
        appt_res = await db.execute(appt_query)
        if appt_res.scalar_one_or_none():
            return True, False

        # 2. Active clinical encounter
        # Must NOT be completed, closed, finalized, or archived
        rec_query = select(MedicalRecord.id).where(
            MedicalRecord.doctor_id == current_user.doctor_id,
            MedicalRecord.patient_id == patient_id,
            MedicalRecord.status.in_(["draft", "in_progress", "active", "admitted"]),
        ).limit(1)
        rec_res = await db.execute(rec_query)
        if rec_res.scalar_one_or_none():
            return True, False

        # Doctor has no active care relationship: check break-glass
        is_valid_bg, _ = validate_break_glass_justification(break_glass_reason)
        if is_valid_bg:
            return True, True
        return False, False

    elif current_user.role == "NURSE":
        # 1. Authoritative Nurse-to-Patient Assignment in clinical.nurse_patient_assignments
        # Connecting this specific nurse to the specific patient within finite active shift window
        npa_query = select(NursePatientAssignment.id).where(
            NursePatientAssignment.nurse_user_id == current_user.id,
            NursePatientAssignment.patient_id == patient_id,
            NursePatientAssignment.is_active.is_(True),
            NursePatientAssignment.shift_start <= func.now(),
            func.now() < NursePatientAssignment.shift_end,
        ).limit(1)
        res = await db.execute(npa_query)
        if res.scalar_one_or_none():
            return True, False

        # Nurse has no active assignment for this patient: check break-glass
        is_valid_bg, _ = validate_break_glass_justification(break_glass_reason)
        if is_valid_bg:
            return True, True
        return False, False

    # Any other role (ADMIN, PATIENT, etc.) is outside clinical care scope
    return False, False


def require_role(allowed_roles: List[str]):
    """
    Dependency factory returning a role validator.
    Raises HTTP 403 Forbidden if user's role is not in allowed_roles.
    """
    async def role_checker(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"INSUFFICIENT_PERMISSIONS: Required one of {allowed_roles}, got {current_user.role}"
            )
        return current_user
    return role_checker


async def get_current_patient_id(
    current_user: CurrentUser = Depends(require_role(["PATIENT"]))
) -> UUID:
    """
    Strict BOLA Dependency for /api/v1/patient/me/* routes.
    Extracts patient_id exclusively from jwt.user_id mapping.
    Prevents client-injected IDOR / target patient_id override.
    """
    if not current_user.patient_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="PATIENT_PROFILE_NOT_FOUND: No clinical patient record linked to this user account."
        )
    return current_user.patient_id


async def get_current_doctor(
    current_user: CurrentUser = Depends(require_role(["DOCTOR"]))
) -> CurrentUser:
    """
    Extracts current doctor profile and ensures doctor_id exists.
    """
    if not current_user.doctor_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="DOCTOR_PROFILE_NOT_FOUND: No doctor profile linked to this account."
        )
    return current_user


async def enforce_clinician_care_scope(
    patient_id: UUID,
    request: Request,
    break_glass_reason: Optional[str],
    current_user: CurrentUser,
    db: AsyncSession,
    allow_query_fallback: bool = True,
) -> CareScopeContext:
    """
    Core care-scope and break-glass enforcement helper.
    Set allow_query_fallback=False for header-only break-glass endpoints.
    """
    if current_user.role == "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="ADMIN_ROLE_PROHIBITED_FROM_CLINICAL_CARE_SCOPE: Administrative roles are prohibited from accessing patient clinical care scope without a clinical profile.",
        )

    if current_user.role not in ["DOCTOR", "NURSE"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"INSUFFICIENT_PERMISSIONS: Role '{current_user.role}' is not authorized for clinical patient access.",
        )

    if allow_query_fallback and not break_glass_reason:
        break_glass_reason = request.query_params.get("break_glass_reason")

    in_scope = False

    if current_user.role == "DOCTOR":
        if not current_user.doctor_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="DOCTOR_PROFILE_NOT_LINKED: User account does not have a linked doctor profile."
            )

        # 1. Active scheduled appointments assigned to this doctor
        appt_query = select(Appointment.id).where(
            Appointment.doctor_id == current_user.doctor_id,
            Appointment.patient_id == patient_id,
            Appointment.status.in_(["scheduled", "confirmed", "in_progress", "arrived"]),
        ).limit(1)
        appt_res = await db.execute(appt_query)
        if appt_res.scalar_one_or_none():
            in_scope = True

        # 2. Active clinical encounter assigned to this doctor and patient
        if not in_scope:
            rec_query = select(MedicalRecord.id).where(
                MedicalRecord.doctor_id == current_user.doctor_id,
                MedicalRecord.patient_id == patient_id,
                MedicalRecord.status.in_(["draft", "in_progress", "active", "admitted"]),
            ).limit(1)
            rec_res = await db.execute(rec_query)
            if rec_res.scalar_one_or_none():
                in_scope = True

    elif current_user.role == "NURSE":
        # Authoritative Nurse-to-Patient Assignment within current finite shift window
        npa_query = select(NursePatientAssignment.id).where(
            NursePatientAssignment.nurse_user_id == current_user.id,
            NursePatientAssignment.patient_id == patient_id,
            NursePatientAssignment.is_active.is_(True),
            NursePatientAssignment.shift_start <= func.now(),
            func.now() < NursePatientAssignment.shift_end,
        ).limit(1)
        res = await db.execute(npa_query)
        if res.scalar_one_or_none():
            in_scope = True

    # If within legitimate care scope: log standard EHR_READ and grant access
    if in_scope:
        audit_entry = ClinicalSecurityAuditLog(
            actor_user_id=current_user.id,
            actor_role=current_user.role,
            patient_id=patient_id,
            action_category="EHR_READ",
            resource_table="clinical.patients",
            resource_id=patient_id,
            justification="IN_CARE_SCOPE",
            ip_address=request.client.host if request.client else None
        )
        db.add(audit_entry)
        await db.commit()

        return CareScopeContext(
            patient_id=patient_id,
            actor_user_id=current_user.id,
            actor_role=current_user.role,
            is_break_glass=False,
            break_glass_reason=None
        )

    # Outside care scope: require authenticated clinical role
    if current_user.role not in ["DOCTOR", "NURSE"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"INSUFFICIENT_PERMISSIONS: Role '{current_user.role}' is not authorized for clinical patient access.",
        )

    # Check break glass justification
    if not break_glass_reason or not break_glass_reason.strip():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="OUT_OF_SCOPE_ACCESS_REQUIRES_BREAK_GLASS_REASON: Access outside assigned care scope requires a clinical justification of at least 15 characters."
        )

    is_valid, validation_msg = validate_break_glass_justification(break_glass_reason)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"OUT_OF_SCOPE_ACCESS_REQUIRES_BREAK_GLASS_REASON: Invalid break-glass justification ({validation_msg}). A valid clinical justification of at least 15 characters is required."
        )

    # Fail closed: commit Break-Glass audit log entry to database before granting access
    try:
        break_glass_audit = ClinicalSecurityAuditLog(
            actor_user_id=current_user.id,
            actor_role=current_user.role,
            patient_id=patient_id,
            action_category="BREAK_GLASS_READ",
            resource_table="clinical.patients",
            resource_id=patient_id,
            justification=validation_msg,
            ip_address=request.client.host if request.client else None
        )
        db.add(break_glass_audit)
        await db.commit()
    except Exception as exc:
        await db.rollback()
        logger.error("[CLINICAL_SECURITY] Failed to persist break-glass audit record: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AUDIT_PERSISTENCE_FAILURE: Could not securely record break-glass audit event. Access denied."
        )

    return CareScopeContext(
        patient_id=patient_id,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        is_break_glass=True,
        break_glass_reason=validation_msg
    )


async def check_clinician_care_scope(
    patient_id: UUID,
    request: Request,
    break_glass_reason: Optional[str] = Header(None, alias="X-Break-Glass-Reason"),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> CareScopeContext:
    """
    Authoritative Clinician Care-Scope Guard (Requirement 1, 5, 6).
    Preserves legacy query-param fallback on existing routes via allow_query_fallback=True.
    """
    return await enforce_clinician_care_scope(
        patient_id=patient_id,
        request=request,
        break_glass_reason=break_glass_reason,
        current_user=current_user,
        db=db,
        allow_query_fallback=True,
    )
