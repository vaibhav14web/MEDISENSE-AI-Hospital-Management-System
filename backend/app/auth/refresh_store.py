"""
backend/app/auth/refresh_store.py
Server-side refresh-token registry supporting atomic rotation, family-wide
revocation, user-wide revocation, and grace-window-aware reuse detection.
Stores token metadata (jti, family_id) only — never raw tokens or hashes.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import ipaddress
from typing import Any, Dict, Literal, Optional, Tuple
from uuid import UUID, uuid4

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth.jwt_handler import create_refresh_token
from backend.app.config import settings
from backend.app.db.models.ai import ClinicalSecurityAuditLog
from backend.app.db.models.auth import Role, User
from backend.app.db.models.clinical import Patient
from backend.app.db.models.hospital import Doctor


REVOKED_REASONS = frozenset({
    "LOGOUT",
    "LOGOUT_ALL",
    "REUSE_DETECTED",
    "USER_DEACTIVATED",
    "PASSWORD_CHANGED",
    "ADMIN",
})


@dataclass
class RotateOutcome:
    status: Literal["ROTATED", "MISSING", "REVOKED", "EXPIRED", "RACE", "REUSED", "USER_INACTIVE"]
    clear_cookies: bool
    detail: str
    user_row: Optional[Any] = None
    new_refresh_token: Optional[str] = None
    new_jti: Optional[UUID] = None
    family_id: Optional[UUID] = None


def _normalize_ip(raw_ip: Optional[str]) -> Optional[str]:
    """
    Validate/normalize IP address for PostgreSQL INET/audit columns after
    stripping whitespace and optional :port (including bracketed IPv6).
    Returns None on anything invalid; never raises.
    """
    if raw_ip is None:
        return None
    try:
        candidate = str(raw_ip).strip()
        if not candidate or len(candidate) > 128:
            return None
        if candidate.startswith("["):
            end_idx = candidate.find("]")
            if end_idx == -1:
                return None
            host_part = candidate[1:end_idx].strip()
            rest = candidate[end_idx + 1:].strip()
            if rest and not (rest.startswith(":") and rest[1:].isdigit()):
                return None
            candidate = host_part
        elif candidate.count(":") == 1:
            host_part, port_part = candidate.split(":", 1)
            if port_part.isdigit():
                candidate = host_part.strip()
        return str(ipaddress.ip_address(candidate))
    except Exception:
        return None


def _validate_reason(reason: str) -> str:
    if reason not in REVOKED_REASONS:
        raise ValueError(f"Unsupported refresh token revocation reason: {reason!r}")
    return reason


async def issue(
    db: AsyncSession,
    user_id: UUID,
    family_id: Optional[UUID] = None,
    ip: Optional[str] = None,
    ua: Optional[str] = None,
    role: Optional[str] = None,
    expires_delta: Optional[timedelta] = None,
) -> Tuple[str, UUID, UUID]:
    """
    Mint a refresh JWT and persist its metadata row in auth.refresh_tokens.
    Caller owns transaction commit.
    """
    jti = uuid4()
    fid = family_id or uuid4()
    delta = expires_delta or timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    now = datetime.now(timezone.utc)
    expires_at = now + delta
    norm_ip = _normalize_ip(ip)
    clean_ua = str(ua)[:1024] if ua else None

    await db.execute(
        text(
            """
            INSERT INTO auth.refresh_tokens (
                jti, family_id, user_id, issued_at, expires_at, created_ip, created_user_agent
            ) VALUES (
                :jti, :fid, :uid, :issued_at, :expires_at, CAST(:ip AS inet), :ua
            )
            """
        ),
        {
            "jti": jti,
            "fid": fid,
            "uid": user_id,
            "issued_at": now,
            "expires_at": expires_at,
            "ip": norm_ip,
            "ua": clean_ua,
        },
    )

    token = create_refresh_token(
        user_id=user_id,
        role=role,
        expires_delta=delta,
        jti=jti,
        family_id=fid,
    )
    return token, jti, fid


async def revoke_family(db: AsyncSession, family_id: UUID, reason: str) -> int:
    """Revoke all unrevoked tokens belonging to family_id."""
    clean_reason = _validate_reason(reason)
    res = await db.execute(
        text(
            """
            UPDATE auth.refresh_tokens
            SET revoked_at = COALESCE(revoked_at, now()),
                revoked_reason = COALESCE(revoked_reason, :reason)
            WHERE family_id = :fid
              AND revoked_at IS NULL
            """
        ),
        {"fid": family_id, "reason": clean_reason},
    )
    return int(res.rowcount or 0)


async def revoke_all_for_user(db: AsyncSession, user_id: UUID, reason: str) -> int:
    """Revoke all unrevoked refresh tokens across all families for user_id."""
    clean_reason = _validate_reason(reason)
    res = await db.execute(
        text(
            """
            UPDATE auth.refresh_tokens
            SET revoked_at = COALESCE(revoked_at, now()),
                revoked_reason = COALESCE(revoked_reason, :reason)
            WHERE user_id = :uid
              AND revoked_at IS NULL
            """
        ),
        {"uid": user_id, "reason": clean_reason},
    )
    return int(res.rowcount or 0)


async def rotate(
    db: AsyncSession,
    claims: Dict[str, Any],
    ip: Optional[str] = None,
    ua: Optional[str] = None,
) -> RotateOutcome:
    """
    Atomically claim an unrotated, unrevoked, unexpired refresh token row and
    issue its replacement in the same family, handling inactive users, multi-tab
    races inside REFRESH_REUSE_GRACE_SECONDS, and post-grace token reuse.
    All DB mutations execute within the caller's single transaction.
    """
    try:
        token_jti = UUID(str(claims["jti"]))
        token_fid = UUID(str(claims["fid"]))
        token_uid = UUID(str(claims["sub"]))
    except (KeyError, ValueError, TypeError):
        return RotateOutcome(
            status="MISSING",
            clear_cookies=True,
            detail="INVALID_REFRESH_TOKEN",
        )

    claim_res = await db.execute(
        text(
            """
            UPDATE auth.refresh_tokens
            SET rotated_at = now()
            WHERE jti = :jti
              AND family_id = :fid
              AND user_id = :uid
              AND rotated_at IS NULL
              AND revoked_at IS NULL
              AND expires_at > now()
            RETURNING jti, family_id, user_id, issued_at, expires_at, rotated_at
            """
        ),
        {"jti": token_jti, "fid": token_fid, "uid": token_uid},
    )
    claimed = claim_res.first()

    if claimed is not None:
        user_query = (
            select(
                User.id,
                User.email,
                User.first_name,
                User.last_name,
                Role.name.label("role"),
                User.is_active,
                Patient.id.label("patient_id"),
                Doctor.id.label("doctor_id"),
            )
            .join(Role, User.role_id == Role.id)
            .outerjoin(Patient, Patient.user_id == User.id)
            .outerjoin(Doctor, Doctor.user_id == User.id)
            .where(User.id == claimed.user_id)
        )
        user_row = (await db.execute(user_query)).first()

        if not user_row or not user_row.is_active:
            await revoke_family(db, claimed.family_id, "USER_DEACTIVATED")
            return RotateOutcome(
                status="USER_INACTIVE",
                clear_cookies=True,
                detail="USER_NOT_FOUND_OR_INACTIVE",
                family_id=claimed.family_id,
            )

        new_token, new_jti, new_fid = await issue(
            db,
            user_id=user_row.id,
            family_id=claimed.family_id,
            ip=ip,
            ua=ua,
            role=user_row.role,
        )
        await db.execute(
            text(
                """
                UPDATE auth.refresh_tokens
                SET replaced_by_jti = :new_jti
                WHERE jti = :old_jti
                """
            ),
            {"new_jti": new_jti, "old_jti": token_jti},
        )
        return RotateOutcome(
            status="ROTATED",
            clear_cookies=False,
            detail="OK",
            user_row=user_row,
            new_refresh_token=new_token,
            new_jti=new_jti,
            family_id=new_fid,
        )

    # Atomic claim updated 0 rows: inspect existing row state without revealing user existence
    existing = (
        await db.execute(
            text(
                """
                SELECT jti, family_id, user_id, expires_at, rotated_at, revoked_at, revoked_reason,
                       EXTRACT(EPOCH FROM (now() - rotated_at)) AS seconds_since_rotated,
                       (expires_at <= now()) AS is_expired
                FROM auth.refresh_tokens
                WHERE jti = :jti
                  AND family_id = :fid
                  AND user_id = :uid
                """
            ),
            {"jti": token_jti, "fid": token_fid, "uid": token_uid},
        )
    ).first()

    if existing is None:
        return RotateOutcome(
            status="MISSING",
            clear_cookies=True,
            detail="INVALID_REFRESH_TOKEN",
        )

    if existing.revoked_at is not None:
        return RotateOutcome(
            status="REVOKED",
            clear_cookies=True,
            detail="REFRESH_TOKEN_REVOKED",
            family_id=existing.family_id,
        )

    if existing.is_expired:
        return RotateOutcome(
            status="EXPIRED",
            clear_cookies=True,
            detail="TOKEN_EXPIRED",
            family_id=existing.family_id,
        )

    if existing.rotated_at is not None:
        grace = settings.REFRESH_REUSE_GRACE_SECONDS
        elapsed = existing.seconds_since_rotated
        if grace > 0 and elapsed is not None and float(elapsed) <= grace:
            return RotateOutcome(
                status="RACE",
                clear_cookies=False,
                detail="REFRESH_RACE",
                family_id=existing.family_id,
            )

        await revoke_family(db, existing.family_id, "REUSE_DETECTED")
        role_row = (
            await db.execute(
                select(Role.name)
                .join(User, User.role_id == Role.id)
                .where(User.id == existing.user_id)
            )
        ).first()
        actor_role = role_row[0] if role_row else "UNKNOWN"
        db.add(
            ClinicalSecurityAuditLog(
                actor_user_id=existing.user_id,
                actor_role=actor_role,
                patient_id=None,
                action_category="REFRESH_TOKEN_REUSED",
                resource_table="auth.refresh_tokens",
                resource_id=existing.family_id,
                justification=(
                    f"Refresh token reuse detected after grace window "
                    f"(jti={existing.jti}, family_id={existing.family_id})"
                ),
                ip_address=_normalize_ip(ip),
            )
        )
        return RotateOutcome(
            status="REUSED",
            clear_cookies=True,
            detail="REFRESH_TOKEN_REUSED",
            family_id=existing.family_id,
        )

    return RotateOutcome(
        status="MISSING",
        clear_cookies=True,
        detail="INVALID_REFRESH_TOKEN",
    )
