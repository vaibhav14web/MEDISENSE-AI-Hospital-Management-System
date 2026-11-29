"""
backend/app/auth/auth_router.py
FastAPI router for user authentication, convenience aliasing, token refresh, and logout.
"""
from datetime import date, datetime, timezone
import base64
import json
import logging
from pathlib import Path
from typing import Optional
from uuid import UUID, uuid4
from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth.dependencies import get_current_user
from backend.app.auth.jwt_handler import (
    create_access_token,
    decode_refresh_token,
)
from backend.app.auth import refresh_store
from backend.app.auth.password import hash_password, verify_password
from backend.app.auth.schemas import (
    CurrentUser,
    LoginRequest,
    PatientRegisterRequest,
    RefreshTokenRequest,
    TokenResponse,
    UserSummary,
)
from backend.app.config import settings
from backend.app.db.models.auth import Role, User
from backend.app.db.models.clinical import Patient
from backend.app.db.models.hospital import Doctor
from backend.app.db.session import get_db

logger = logging.getLogger("ai_hms.auth.auth_router")
router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])

# Convenience login domain alias mapping
CONVENIENCE_ALIAS_MAP = {
    "admin@aihms.in": "admin@hospital.com",
    "doctor@aihms.in": "doctor@hospital.com",
    "nurse@aihms.in": "nurse@hospital.com",
    "patient@aihms.in": "patient@example.com",
}

# Permitted fallback passwords ONLY recognized when isolated development demo auth is explicitly enabled
DEV_PERMITTED_DEMO_PASSWORDS = {
    "Password123!",
    "Patient@123",
    "Doctor@123",
    "Nurse@123",
    "Admin@123",
}



def _extract_client_meta(request: Optional[Request]) -> tuple[Optional[str], Optional[str]]:
    if request is None:
        return None, None
    raw_ip: Optional[str] = None
    trusted_count = settings.TRUSTED_PROXY_COUNT
    if trusted_count == 0 and settings.TRUST_FORWARDED_FOR:
        trusted_count = 1
    if trusted_count > 0:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded is not None:
            hops = [h.strip() for h in forwarded.split(",") if h.strip()]
            if len(hops) >= trusted_count:
                raw_ip = hops[-trusted_count]
            elif request.client:
                raw_ip = request.client.host
        elif request.client:
            raw_ip = request.client.host
    elif request.client:
        raw_ip = request.client.host
    ua = request.headers.get("user-agent")
    return refresh_store._normalize_ip(raw_ip), ua


def _set_auth_cookies(response: Response, refresh_token: str, role: str) -> None:
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="lax",
        path="/",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
    )
    response.set_cookie(
        key="ai_hms_portal_role",
        value=role,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="lax",
        path="/",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
    )


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(key="refresh_token", path="/")
    response.delete_cookie(key="refresh_token", path="/api/v1/auth")
    response.delete_cookie(key="ai_hms_portal_role", path="/")


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    response: Response,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Authenticate via bcrypt against auth.users.
    Supports convenience aliasing for the 4 demo viva accounts (@aihms.in -> @hospital.com).
    Returns 15-minute JWT access token and sets HTTP-only refresh token cookie.
    """
    clean_email = payload.email.strip().lower()
    effective_email = CONVENIENCE_ALIAS_MAP.get(clean_email, clean_email)

    query = (
        select(
            User.id,
            User.email,
            User.password_hash,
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
        .where(User.email == effective_email)
    )
    result = await db.execute(query)
    user_row = result.first()

    if not user_row:
        # Constant-time dummy verification to mitigate username enumeration and timing side-channels
        verify_password("dummy_password", "$2b$12$e8k4hF1gXz7vYm2wN9qLuOH3dK6jS5bA1c0pQ2rT4uW6yI8oE0aCe")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="INVALID_CREDENTIALS: Invalid email or password."
        )

    if not user_row.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="ACCOUNT_INACTIVE: This account has been deactivated."
        )

    # 1. Mandatory cryptographic bcrypt verification against stored password hash
    is_valid_pw = verify_password(payload.password, user_row.password_hash)

    # 2. Isolated development demo fallback (strictly disabled in production)
    if not is_valid_pw and settings.is_demo_auth_allowed():
        if clean_email in CONVENIENCE_ALIAS_MAP and payload.password in DEV_PERMITTED_DEMO_PASSWORDS:
            is_valid_pw = True

    if not is_valid_pw:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="INVALID_CREDENTIALS: Invalid email or password."
        )

    access_token = create_access_token(
        user_id=user_row.id,
        email=clean_email,  # Preserve logged-in identifier
        role=user_row.role,
        patient_id=user_row.patient_id,
        doctor_id=user_row.doctor_id
    )

    ip, ua = _extract_client_meta(request)
    refresh_token, _, _ = await refresh_store.issue(
        db,
        user_id=user_row.id,
        ip=ip,
        ua=ua,
        role=user_row.role,
    )
    await db.commit()

    # Set secure HTTP-only refresh token & portal role cookies with unchanged flags
    _set_auth_cookies(response, refresh_token, user_row.role)

    user_summary = UserSummary(
        id=user_row.id,
        email=clean_email,
        first_name=user_row.first_name,
        last_name=user_row.last_name,
        role=user_row.role,
        patient_id=user_row.patient_id,
        doctor_id=user_row.doctor_id,
        is_active=user_row.is_active
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=user_summary
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token_endpoint(
    response: Response,
    request: Request,
    payload: Optional[RefreshTokenRequest] = None,
    refresh_token: Optional[str] = Cookie(None),
    db: AsyncSession = Depends(get_db)
):
    """
    Refreshes access token using refresh token provided in HTTP-only cookie or request body.
    Enforces single-use atomic rotation, grace-window race handling, and reuse detection.
    """
    token_val = refresh_token
    if not token_val and payload and payload.refresh_token:
        token_val = payload.refresh_token

    if not token_val:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="REFRESH_TOKEN_MISSING"
        )

    try:
        claims = decode_refresh_token(token_val)
    except HTTPException as exc:
        if exc.detail == "TOKEN_EXPIRED":
            err_resp = JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": exc.detail},
                headers=exc.headers,
            )
            _clear_auth_cookies(err_resp)
            return err_resp
        raise

    if claims.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="INVALID_TOKEN_TYPE: Expected refresh token"
        )

    ip, ua = _extract_client_meta(request)
    outcome = await refresh_store.rotate(db, claims, ip=ip, ua=ua)
    await db.commit()

    if outcome.status != "ROTATED":
        err_resp = JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": outcome.detail},
            headers={"WWW-Authenticate": "Bearer"},
        )
        if outcome.clear_cookies:
            _clear_auth_cookies(err_resp)
        return err_resp

    user_row = outcome.user_row
    new_access_token = create_access_token(
        user_id=user_row.id,
        email=user_row.email,
        role=user_row.role,
        patient_id=user_row.patient_id,
        doctor_id=user_row.doctor_id
    )

    # Update root cookies with rotated refresh token (preserving exact flags)
    _set_auth_cookies(response, outcome.new_refresh_token, user_row.role)

    user_summary = UserSummary(
        id=user_row.id,
        email=user_row.email,
        first_name=user_row.first_name,
        last_name=user_row.last_name,
        role=user_row.role,
        patient_id=user_row.patient_id,
        doctor_id=user_row.doctor_id,
        is_active=user_row.is_active
    )

    return TokenResponse(
        access_token=new_access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=user_summary
    )


@router.post("/logout")
async def logout(
    response: Response,
    request: Request,
    refresh_token: Optional[str] = Cookie(None),
    db: AsyncSession = Depends(get_db),
):
    """
    Revokes the refresh token family if a valid token is present (ignoring expiry),
    clears both refresh cookie paths + portal role cookie, and returns 200 idempotently.
    """
    token_val = refresh_token
    if not token_val:
        try:
            raw_body = await request.body()
            if raw_body:
                parsed = json.loads(raw_body.decode("utf-8"))
                if isinstance(parsed, dict) and isinstance(parsed.get("refresh_token"), str):
                    token_val = parsed["refresh_token"]
        except Exception:
            token_val = None

    fid: Optional[UUID] = None
    if token_val:
        try:
            claims = decode_refresh_token(token_val, verify_exp=False)
            fid = UUID(str(claims["fid"]))
        except (HTTPException, ValueError, KeyError, TypeError):
            fid = None

    if fid is not None:
        try:
            await refresh_store.revoke_family(db, fid, "LOGOUT")
            await db.commit()
        except Exception:
            await db.rollback()
            logger.exception("Failed to revoke refresh token family during logout (family_id=%s)", fid)
            err_resp = JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={"detail": "LOGOUT_REVOCATION_FAILED"},
            )
            _clear_auth_cookies(err_resp)
            return err_resp

    _clear_auth_cookies(response)
    return {"message": "Logged out successfully"}


@router.post("/logout-all")
async def logout_all(
    response: Response,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Revokes all active refresh token families belonging to the authenticated user.
    """
    revoked_count = await refresh_store.revoke_all_for_user(db, current_user.id, "LOGOUT_ALL")
    await db.commit()
    _clear_auth_cookies(response)
    return {"message": "Logged out of all sessions", "revoked_count": revoked_count}


@router.get("/me", response_model=UserSummary)
async def get_my_profile(
    current_user: CurrentUser = Depends(get_current_user)
):
    """
    Returns current authenticated user profile.
    """
    return UserSummary(
        id=current_user.id,
        email=current_user.email,
        first_name=current_user.first_name,
        last_name=current_user.last_name,
        role=current_user.role,
        patient_id=current_user.patient_id,
        doctor_id=current_user.doctor_id,
        is_active=current_user.is_active
    )


@router.post("/register-patient", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register_new_patient(
    payload: PatientRegisterRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
    request: Request = None,
):
    """
    Enterprise Patient Registration Endpoint.
    1. Checks if email is already taken.
    2. Hashes password using bcrypt.
    3. Inserts into auth.users with role 'PATIENT'.
    4. Inserts into clinical.patients with demographics, contacts.
    5. Optionally seeds initial allergies & pre-existing conditions.
    6. Returns 15-minute JWT access token & sets HTTP-only refresh cookie.
    """
    clean_email = payload.email.strip().lower()

    # 1. Duplicate check
    check_user = await db.execute(
        text("SELECT id FROM auth.users WHERE lower(email) = :email"),
        {"email": clean_email}
    )
    if check_user.first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="EMAIL_ALREADY_REGISTERED: An account with this email address already exists."
        )

    # 2. Lookup role_id for PATIENT
    role_res = await db.execute(
        text("SELECT id FROM auth.roles WHERE upper(name) = 'PATIENT' LIMIT 1")
    )
    role_row = role_res.first()
    if not role_row:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="ROLE_NOT_CONFIGURED: PATIENT role not found in auth.roles."
        )
    patient_role_id = role_row[0]

    # 3. Insert auth.users
    new_user_id = uuid4()
    hashed_pw = hash_password(payload.password)
    now = datetime.now(timezone.utc)

    await db.execute(
        text("""
            INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active, created_at, updated_at)
            VALUES (:id, :email, :pw, :fn, :ln, :rid, TRUE, :now, :now)
        """),
        {
            "id": new_user_id,
            "email": clean_email,
            "pw": hashed_pw,
            "fn": payload.first_name.strip(),
            "ln": payload.last_name.strip(),
            "rid": patient_role_id,
            "now": now
        }
    )

    # 4. Insert clinical.patients
    new_patient_id = uuid4()
    default_dob = payload.date_of_birth or date(1990, 1, 1)

    await db.execute(
        text("""
            INSERT INTO clinical.patients (
                id, user_id, date_of_birth, gender, blood_group, phone, address,
                emergency_contact_name, emergency_contact_phone, created_at, updated_at
            )
            VALUES (
                :pid, :uid, :dob, :gender, :bg, :phone, :addr,
                :ecn, :ecp, :now, :now
            )
        """),
        {
            "pid": new_patient_id,
            "uid": new_user_id,
            "dob": default_dob,
            "gender": payload.gender,
            "bg": payload.blood_group or "O+",
            "phone": payload.phone,
            "addr": payload.address or "New Delhi, India",
            "ecn": payload.emergency_contact_name or "Family Member",
            "ecp": payload.emergency_contact_phone or payload.phone,
            "now": now
        }
    )

    # 5. Insert initial allergies if specified
    if payload.initial_allergies:
        for allergen in payload.initial_allergies:
            if allergen and allergen.strip():
                await db.execute(
                    text("""
                        INSERT INTO clinical.allergies (
                            id, patient_id, allergen, allergen_type, severity, reaction, status, drug_class, recorded_at, created_at, updated_at
                        )
                        VALUES (
                            :aid, :pid, :allergen, 'drug', 'moderate', 'Rash and swelling', 'active', :dclass, :now, :now, :now
                        )
                    """),
                    {
                        "aid": uuid4(),
                        "pid": new_patient_id,
                        "allergen": allergen.strip(),
                        "dclass": allergen.strip(),
                        "now": now
                    }
                )

    # 6. Insert initial chronic conditions if specified
    if payload.chronic_conditions:
        for cond in payload.chronic_conditions:
            if cond and cond.strip():
                await db.execute(
                    text("""
                        INSERT INTO clinical.diagnoses (
                            id, patient_id, diagnosis_code, coding_system, diagnosis_name, description, status, diagnosed_at, created_at, updated_at
                        )
                        VALUES (
                            :did, :pid, 'R69', 'ICD-10', :dname, 'Self-reported medical history during onboarding', 'active', :now, :now, :now
                        )
                    """),
                    {
                        "did": uuid4(),
                        "pid": new_patient_id,
                        "dname": cond.strip(),
                        "now": now
                    }
                )

    # 6b. Process uploaded clinical documents (prescriptions, lab reports, discharge summaries)
    if payload.uploaded_documents:
        doc_dir = Path(settings.IMAGE_UPLOADS_DIR) / "documents"
        doc_dir.mkdir(parents=True, exist_ok=True)

        allowed_formats = {"PDF", "PNG", "JPEG", "JPG"}
        max_doc_bytes = 10 * 1024 * 1024  # 10MB limit

        for doc in payload.uploaded_documents:
            fmt = (doc.file_format or "PDF").strip().upper()
            if fmt == "JPG":
                fmt = "JPEG"
            if fmt not in allowed_formats:
                fmt = "PDF"

            file_size = doc.file_size_bytes or 0
            doc_id = uuid4()
            ext = "pdf" if fmt == "PDF" else ("png" if fmt == "PNG" else "jpeg")
            saved_path = doc_dir / f"doc_{doc_id}.{ext}"

            if doc.data_base64:
                try:
                    raw_bytes = base64.b64decode(doc.data_base64)
                    if len(raw_bytes) <= max_doc_bytes:
                        file_size = len(raw_bytes)
                        with open(saved_path, "wb") as f:
                            f.write(raw_bytes)
                except Exception:
                    pass

            doc_uri = str(saved_path) if saved_path.exists() else f"uploads/documents/doc_{doc_id}.{ext}"
            doc_type = doc.document_type or "Prescription"
            modality = "PR" if "prescrip" in doc_type.lower() else "DOC"

            meta = json.dumps({
                "original_filename": doc.document_name,
                "document_type": doc_type,
                "notes": doc.notes or "Uploaded during MPI registration",
            })

            await db.execute(
                text("""
                    INSERT INTO imaging.medical_images (
                        id, patient_id, image_type, modality, file_uri, file_format,
                        file_size_bytes, body_part, study_date, uploaded_at, uploaded_by, status, metadata,
                        created_at, updated_at
                    )
                    VALUES (
                        :id, :pid, :itype, :mod, :uri, :fmt,
                        :sz, 'GENERAL', :now, :now, :uid, 'available', CAST(:meta AS jsonb),
                        :now, :now
                    )
                """),
                {
                    "id": doc_id,
                    "pid": new_patient_id,
                    "itype": doc_type,
                    "mod": modality,
                    "uri": doc_uri,
                    "fmt": fmt,
                    "sz": max(file_size, 1),
                    "now": now,
                    "uid": new_user_id,
                    "meta": meta,
                }
            )

    # 7. Create JWT Access and Server-Tracked Refresh Tokens in same transaction
    ip, ua = _extract_client_meta(request)
    refresh_token, _, _ = await refresh_store.issue(
        db,
        user_id=new_user_id,
        ip=ip,
        ua=ua,
        role="PATIENT",
    )

    await db.commit()

    access_token = create_access_token(
        user_id=new_user_id,
        email=clean_email,
        role="PATIENT",
        patient_id=new_patient_id,
        doctor_id=None
    )

    _set_auth_cookies(response, refresh_token, "PATIENT")

    user_summary = UserSummary(
        id=new_user_id,
        email=clean_email,
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        role="PATIENT",
        patient_id=new_patient_id,
        doctor_id=None,
        is_active=True
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=user_summary
    )

