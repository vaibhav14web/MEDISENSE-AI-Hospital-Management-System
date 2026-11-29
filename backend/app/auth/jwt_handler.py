"""
backend/app/auth/jwt_handler.py
JWT token minting, claim verification, and token extraction using PyJWT.
Implements SEC-002: Purpose-separated access & refresh keys, fail-closed validation,
explicit algorithm enforcement (HS256 only), and leakage-free error handling.
"""
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from uuid import UUID, uuid4
import jwt
from fastapi import HTTPException, status
from backend.app.config import settings


def create_access_token(
    user_id: UUID,
    email: str,
    role: str,
    patient_id: Optional[UUID] = None,
    doctor_id: Optional[UUID] = None,
    expires_delta: Optional[timedelta] = None
) -> str:
    """
    Mints a 15-minute JWT access token with user roles, patient_id, and doctor_id claims.
    Signed using the purpose-separated JWT_SECRET_KEY.
    """
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))

    payload: Dict[str, Any] = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "patient_id": str(patient_id) if patient_id else None,
        "doctor_id": str(doctor_id) if doctor_id else None,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp())
    }

    return jwt.encode(payload, settings.get_jwt_access_secret(), algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(
    user_id: UUID,
    role: Optional[str] = None,
    expires_delta: Optional[timedelta] = None,
    jti: Optional[UUID] = None,
    family_id: Optional[UUID] = None,
) -> str:
    """
    Mints a 7-day refresh token bound to a server-tracked jti and token family (fid).
    Signed using the purpose-separated JWT_REFRESH_SECRET_KEY.
    """
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS))
    token_jti = jti or uuid4()
    token_fid = family_id or uuid4()

    payload: Dict[str, Any] = {
        "sub": str(user_id),
        "type": "refresh",
        "jti": str(token_jti),
        "fid": str(token_fid),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp())
    }
    if role:
        payload["role"] = role

    return jwt.encode(payload, settings.get_jwt_refresh_secret(), algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> Dict[str, Any]:
    """
    Decodes and verifies a JWT access token using the access secret key.
    Enforces algorithm HS256, verifies expiry, and validates 'type' == 'access'.
    Raises standardized HTTP 401 exceptions on error without leaking secret material.
    """
    try:
        payload = jwt.decode(
            token,
            settings.get_jwt_access_secret(),
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["exp", "iat", "sub"]}
        )
        if payload.get("type") != "access":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="INVALID_TOKEN_TYPE: Expected access token",
                headers={"WWW-Authenticate": "Bearer"}
            )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="TOKEN_EXPIRED",
            headers={"WWW-Authenticate": "Bearer"}
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="INVALID_TOKEN",
            headers={"WWW-Authenticate": "Bearer"}
        )


def decode_refresh_token(token: str, verify_exp: bool = True) -> Dict[str, Any]:
    """
    Decodes and verifies a JWT refresh token using the refresh secret key.
    Enforces algorithm HS256, requires exp/iat/sub/jti/fid claims, and validates 'type' == 'refresh'.
    Legacy refresh tokens lacking jti or fid are rejected with 401 REFRESH_TOKEN_LEGACY.
    Raises standardized HTTP 401 exceptions on error without leaking secret material.
    """
    try:
        payload = jwt.decode(
            token,
            settings.get_jwt_refresh_secret(),
            algorithms=[settings.JWT_ALGORITHM],
            options={
                "require": ["exp", "iat", "sub", "jti", "fid"],
                "verify_exp": verify_exp,
            }
        )
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="INVALID_TOKEN_TYPE: Expected refresh token",
                headers={"WWW-Authenticate": "Bearer"}
            )
        # Validate jti & fid are well-formed UUIDs
        try:
            UUID(str(payload["jti"]))
            UUID(str(payload["fid"]))
        except (ValueError, TypeError):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="REFRESH_TOKEN_LEGACY",
                headers={"WWW-Authenticate": "Bearer"}
            )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="TOKEN_EXPIRED",
            headers={"WWW-Authenticate": "Bearer"}
        )
    except jwt.MissingRequiredClaimError as exc:
        if exc.claim in ("jti", "fid"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="REFRESH_TOKEN_LEGACY",
                headers={"WWW-Authenticate": "Bearer"}
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="INVALID_TOKEN",
            headers={"WWW-Authenticate": "Bearer"}
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="INVALID_TOKEN",
            headers={"WWW-Authenticate": "Bearer"}
        )


def decode_token(token: str) -> Dict[str, Any]:
    """
    Backwards-compatible decode helper.
    Attempts to decode as access token first, then as refresh token.
    Raises standardized HTTP 401 exceptions on error without leaking secret material.
    """
    try:
        return decode_access_token(token)
    except HTTPException as e:
        if e.detail == "TOKEN_EXPIRED":
            raise
        # If invalid with access key (or wrong type), attempt refresh key
        try:
            return decode_refresh_token(token)
        except HTTPException:
            # Re-raise original access failure
            raise e
