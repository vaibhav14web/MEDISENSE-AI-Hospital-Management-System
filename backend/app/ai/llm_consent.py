"""
backend/app/ai/llm_consent.py
SEC-003: Cloud LLM Consent and Patient-Data Egress Security Engine.

Enforces:
1. Local-first default: Ollama stays on-premise; no consent check needed for internal local inference.
2. Cloud egress gate: External cloud LLM (Google Gemini) strictly requires active, non-revoked patient consent.
3. Informed, purpose-specific, metadata-only consent records in clinical.patient_cloud_consents.
4. Immediate fail-closed pre-dispatch verification before any external HTTP request is initiated.
5. Append-only, PHI-free audit logging into ai.clinical_security_audit_logs.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import settings

logger = logging.getLogger(__name__)


# ============================================================================
# Standardized Security Exceptions (Fail-Closed, Sanitized)
# ============================================================================

class CloudConsentRequiredError(HTTPException):
    def __init__(self, detail: str = "CLOUD_CONSENT_REQUIRED: Valid patient consent is required before transmitting patient data to external cloud LLM providers."):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"}
        )


class CloudConsentRevokedError(HTTPException):
    def __init__(self, detail: str = "CLOUD_CONSENT_REVOKED: Patient consent for cloud processing has been revoked."):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"}
        )


class CloudProviderDisabledError(HTTPException):
    def __init__(self, detail: str = "CLOUD_PROVIDER_DISABLED: External cloud LLM providers are disabled in system configuration."):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"}
        )


class InvalidProviderError(HTTPException):
    def __init__(self, detail: str = "INVALID_PROVIDER: Requested LLM provider is unsupported or invalid."):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"}
        )


# Whitelist of explicitly authorized comprehensive consent policies that permit wildcard purpose
AUTHORIZED_COMPREHENSIVE_POLICIES = frozenset({
    "v1.0-comprehensive",
    "v2.0-enterprise-all",
})


@dataclass
class ConsentDecision:
    allowed: bool
    status: str
    reason: str
    consent_id: Optional[UUID] = None
    correlation_id: str = ""


# ============================================================================
# Centralized Audit Logger for Consent & Egress Decisions
# ============================================================================

async def log_consent_audit_event(
    db: AsyncSession,
    action_category: str,
    patient_id: Optional[UUID],
    actor_user_id: Optional[UUID],
    actor_role: Optional[str],
    provider: str,
    purpose: str,
    outcome: str,
    reason: str,
    consent_id: Optional[UUID] = None,
    correlation_id: Optional[str] = None,
) -> None:
    """
    Appends an immutable security audit entry into ai.clinical_security_audit_logs.
    Strictly sanitizes metadata: NEVER logs patient names, clinical notes,
    medical history, full prompts, model responses, or API credentials.
    """
    if correlation_id is None:
        correlation_id = str(uuid4())

    justification_payload = {
        "provider": provider,
        "purpose": purpose,
        "outcome": outcome,
        "reason": reason,
        "correlation_id": correlation_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    justification_str = json.dumps(justification_payload, separators=(",", ":"))

    try:
        # Fallback to patient's user ID or an existing system user UUID if actor_user_id not passed
        effective_actor = actor_user_id
        if effective_actor is None and patient_id:
            p_res = await db.execute(
                text("SELECT user_id FROM clinical.patients WHERE id = :pid"),
                {"pid": patient_id},
            )
            p_row = p_res.first()
            if p_row and p_row[0]:
                effective_actor = p_row[0]

        if effective_actor is None:
            sys_res = await db.execute(text("SELECT id FROM auth.users ORDER BY created_at ASC LIMIT 1"))
            sys_row = sys_res.first()
            if sys_row and sys_row[0]:
                effective_actor = sys_row[0]

        effective_role = actor_role or "SYSTEM"

        # Check if patient_id exists in clinical.patients to satisfy foreign key constraint
        valid_patient_fk = None
        if patient_id:
            pat_res = await db.execute(
                text("SELECT id FROM clinical.patients WHERE id = :pid"),
                {"pid": patient_id},
            )
            if pat_res.first():
                valid_patient_fk = patient_id

        await db.execute(
            text(
                """
                INSERT INTO ai.clinical_security_audit_logs (
                    id, actor_user_id, actor_role, patient_id,
                    action_category, resource_table, resource_id,
                    justification, created_at
                ) VALUES (
                    :id, :actor_id, :role, :patient_id,
                    :cat, 'clinical.patient_cloud_consents', :res_id,
                    :just, :now
                )
                """
            ),
            {
                "id": uuid4(),
                "actor_id": effective_actor,
                "role": effective_role,
                "patient_id": valid_patient_fk,
                "cat": action_category,
                "res_id": consent_id,
                "just": justification_str,
                "now": datetime.now(timezone.utc),
            },
        )
        await db.commit()
    except Exception as exc:
        await db.rollback()
        logger.exception("Failed to append clinical security audit log: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="CONSENT_AUDIT_LOG_FAILED: Failed to append mandatory clinical security audit trail. Cloud egress aborted.",
        ) from exc


# ============================================================================
# Core Consent Decision Engine
# ============================================================================

async def check_cloud_consent(
    patient_id: Optional[UUID],
    provider: str,
    purpose: str,
    db: AsyncSession,
    actor_user_id: Optional[UUID] = None,
    actor_role: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> ConsentDecision:
    """
    Immediate fail-closed pre-dispatch authorization check.
    Must be called immediately before any external network request is dispatched.
    """
    if correlation_id is None:
        correlation_id = str(uuid4())

    # 1. Validate provider naming
    if provider not in ("ollama", "gemini"):
        raise InvalidProviderError(f"INVALID_PROVIDER: '{provider}' is not supported.")

    # 2. Local on-premise provider (Ollama) requires no cloud consent
    if provider == "ollama":
        return ConsentDecision(
            allowed=True,
            status="ALLOWED",
            reason="LOCAL_ON_PREMISE_INFERENCE",
            correlation_id=correlation_id,
        )

    # 3. Cloud Provider (Gemini): Verify system-level cloud enablement
    if not settings.ENABLE_CLOUD_LLM:
        await log_consent_audit_event(
            db=db,
            action_category="CLOUD_LLM_EGRESS_BLOCKED",
            patient_id=patient_id,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            provider=provider,
            purpose=purpose,
            outcome="BLOCKED",
            reason="SYSTEM_CLOUD_LLM_DISABLED",
            correlation_id=correlation_id,
        )
        raise CloudProviderDisabledError()

    if not settings.GEMINI_API_KEY or not str(settings.GEMINI_API_KEY).strip():
        await log_consent_audit_event(
            db=db,
            action_category="CLOUD_LLM_EGRESS_BLOCKED",
            patient_id=patient_id,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            provider=provider,
            purpose=purpose,
            outcome="BLOCKED",
            reason="MISSING_PROVIDER_CREDENTIALS",
            correlation_id=correlation_id,
        )
        raise CloudProviderDisabledError(detail="CLOUD_PROVIDER_DISABLED: Provider credentials not configured.")

    # 4. If purpose is non-patient public health epidemiology without individual patient data
    if purpose == "PUBLIC_HEALTH_EPIDEMIOLOGY" and patient_id is None:
        await log_consent_audit_event(
            db=db,
            action_category="CLOUD_LLM_EGRESS_AUTHORIZED",
            patient_id=None,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            provider=provider,
            purpose=purpose,
            outcome="ALLOWED",
            reason="NON_PHI_PUBLIC_HEALTH_BRIEF",
            correlation_id=correlation_id,
        )
        return ConsentDecision(
            allowed=True,
            status="ALLOWED",
            reason="NON_PHI_PUBLIC_HEALTH_BRIEF",
            correlation_id=correlation_id,
        )

    # 5. For any clinical patient processing, patient_id is strictly mandatory
    if not patient_id:
        await log_consent_audit_event(
            db=db,
            action_category="CLOUD_LLM_EGRESS_BLOCKED",
            patient_id=None,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            provider=provider,
            purpose=purpose,
            outcome="BLOCKED",
            reason="MISSING_PATIENT_IDENTIFIER",
            correlation_id=correlation_id,
        )
        raise CloudConsentRequiredError(
            detail="CLOUD_CONSENT_REQUIRED: Patient identifier is required to verify cloud LLM consent."
        )

    # 6. Query clinical.patient_cloud_consents in PostgreSQL
    res = await db.execute(
        text(
            """
            SELECT id, provider, purpose, status, consent_policy_version, granted_at, revoked_at
            FROM clinical.patient_cloud_consents
            WHERE patient_id = :pid AND provider = :provider
            ORDER BY created_at DESC
            LIMIT 1
            """
        ),
        {"pid": patient_id, "provider": provider},
    )
    row = res.mappings().first()

    # 6a. Missing consent
    if not row:
        await log_consent_audit_event(
            db=db,
            action_category="CLOUD_LLM_EGRESS_BLOCKED",
            patient_id=patient_id,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            provider=provider,
            purpose=purpose,
            outcome="BLOCKED",
            reason="NO_CONSENT_RECORD_FOUND",
            correlation_id=correlation_id,
        )
        raise CloudConsentRequiredError(
            detail="CLOUD_CONSENT_REQUIRED: No cloud processing consent found for this patient."
        )

    # 6b. Revoked, non-granted, or incomplete consent (must have status 'GRANTED', valid granted_at, null revoked_at)
    if (
        row["status"] != "GRANTED"
        or row["revoked_at"] is not None
        or row.get("granted_at") is None
    ):
        await log_consent_audit_event(
            db=db,
            action_category="CLOUD_LLM_EGRESS_BLOCKED",
            patient_id=patient_id,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            provider=provider,
            purpose=purpose,
            outcome="BLOCKED",
            reason="CONSENT_NOT_GRANTED_OR_REVOKED",
            consent_id=row["id"],
            correlation_id=correlation_id,
        )
        if row["status"] == "REVOKED" or row["revoked_at"] is not None:
            raise CloudConsentRevokedError()
        raise CloudConsentRequiredError(
            detail=f"CLOUD_CONSENT_REQUIRED: Consent record status is '{row['status']}' with incomplete grant authorization."
        )

    # 6c. Purpose-specific validation
    record_purpose = str(row["purpose"] or "").upper().strip()
    req_purpose = str(purpose or "").upper().strip()
    policy_ver = str(row.get("consent_policy_version") or "").lower().strip()

    if not record_purpose or not req_purpose:
        await log_consent_audit_event(
            db=db,
            action_category="CLOUD_LLM_EGRESS_BLOCKED",
            patient_id=patient_id,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            provider=provider,
            purpose=purpose,
            outcome="BLOCKED",
            reason="EMPTY_PURPOSE_SPECIFICATION",
            consent_id=row["id"],
            correlation_id=correlation_id,
        )
        raise CloudConsentRequiredError(detail="CLOUD_CONSENT_REQUIRED: Incomplete or empty purpose in consent record.")

    # Wildcard ALL_PURPOSES check:
    if record_purpose == "ALL_PURPOSES":
        if policy_ver not in AUTHORIZED_COMPREHENSIVE_POLICIES:
            await log_consent_audit_event(
                db=db,
                action_category="CLOUD_LLM_EGRESS_BLOCKED",
                patient_id=patient_id,
                actor_user_id=actor_user_id,
                actor_role=actor_role,
                provider=provider,
                purpose=purpose,
                outcome="BLOCKED",
                reason=f"UNAUTHORIZED_WILDCARD_POLICY_{policy_ver}",
                consent_id=row["id"],
                correlation_id=correlation_id,
            )
            raise CloudConsentRequiredError(
                detail=f"CLOUD_CONSENT_REQUIRED: Wildcard purpose 'ALL_PURPOSES' is not authorized under policy version '{policy_ver}'. Requires an explicitly authorized comprehensive consent policy."
            )
    elif record_purpose != req_purpose:
        await log_consent_audit_event(
            db=db,
            action_category="CLOUD_LLM_EGRESS_BLOCKED",
            patient_id=patient_id,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            provider=provider,
            purpose=purpose,
            outcome="BLOCKED",
            reason=f"PURPOSE_MISMATCH: granted={record_purpose}, requested={req_purpose}",
            consent_id=row["id"],
            correlation_id=correlation_id,
        )
        raise CloudConsentRequiredError(
            detail=f"CLOUD_CONSENT_REQUIRED: Consent granted for '{record_purpose}' does not authorize '{req_purpose}'."
        )

    # 6d. Valid, active consent confirmed
    await log_consent_audit_event(
        db=db,
        action_category="CLOUD_LLM_EGRESS_AUTHORIZED",
        patient_id=patient_id,
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        provider=provider,
        purpose=purpose,
        outcome="ALLOWED",
        reason="VALID_CONSENT_VERIFIED",
        consent_id=row["id"],
        correlation_id=correlation_id,
    )

    return ConsentDecision(
        allowed=True,
        status="ALLOWED",
        reason="VALID_CONSENT_VERIFIED",
        consent_id=row["id"],
        correlation_id=correlation_id,
    )


# ============================================================================
# Consent Management Helpers (Grant & Revoke)
# ============================================================================

async def grant_cloud_consent(
    patient_id: UUID,
    provider: str,
    purpose: str,
    consent_policy_version: str,
    db: AsyncSession,
    actor_user_id: UUID,
    actor_role: str,
) -> Dict[str, Any]:
    """
    Records an explicit, informed patient consent decision for cloud LLM processing.
    Enforces:
    1. Explicit non-empty provider and purpose.
    2. Wildcard ALL_PURPOSES requires an authorized comprehensive policy.
    3. Consent must originate from an authenticated patient owning the patient record.
    """
    if not provider or not str(provider).strip():
        raise InvalidProviderError("Provider must be explicitly supplied.")
    if not purpose or not str(purpose).strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="INVALID_CONSENT: purpose must be explicitly supplied.",
        )

    cleaned_provider = str(provider).strip().lower()
    cleaned_purpose = str(purpose).strip().upper()
    cleaned_policy = str(consent_policy_version).strip().lower()

    if cleaned_provider not in ("gemini", "cloud_llm"):
        raise InvalidProviderError(f"Unsupported cloud provider '{provider}'.")

    # Property 3: Wildcard ALL_PURPOSES validation
    if cleaned_purpose == "ALL_PURPOSES" and cleaned_policy not in AUTHORIZED_COMPREHENSIVE_POLICIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"INVALID_CONSENT_POLICY: Wildcard purpose 'ALL_PURPOSES' requires an authorized comprehensive policy (e.g. {sorted(AUTHORIZED_COMPREHENSIVE_POLICIES)}). Standard policies require specific purposes.",
        )

    # Property 4: Caller must be PATIENT and owner of patient_id
    if actor_role != "PATIENT":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"UNAUTHORIZED_CONSENT_ACTION: Only the authenticated patient can grant consent. Role '{actor_role}' is not authorized.",
        )

    p_check = await db.execute(
        text("SELECT user_id FROM clinical.patients WHERE id = :pid"),
        {"pid": patient_id},
    )
    p_row = p_check.first()
    if not p_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"PATIENT_NOT_FOUND: Patient '{patient_id}' does not exist.",
        )
    if str(p_row[0]) != str(actor_user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="FORBIDDEN_PATIENT_SUBSTITUTION: Authenticated user is not the owner of this patient record.",
        )

    now = datetime.now(timezone.utc)
    consent_id = uuid4()

    await db.execute(
        text(
            """
            INSERT INTO clinical.patient_cloud_consents (
                id, patient_id, provider, purpose, status,
                consent_policy_version, granted_at, revoked_at,
                created_at, updated_at
            ) VALUES (
                :id, :pid, :provider, :purpose, 'GRANTED',
                :ver, :now, NULL, :now, :now
            )
            """
        ),
        {
            "id": consent_id,
            "pid": patient_id,
            "provider": cleaned_provider,
            "purpose": cleaned_purpose,
            "ver": consent_policy_version,
            "now": now,
        },
    )
    await db.commit()

    await log_consent_audit_event(
        db=db,
        action_category="CLOUD_CONSENT_GRANTED",
        patient_id=patient_id,
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        provider=cleaned_provider,
        purpose=cleaned_purpose,
        outcome="GRANTED",
        reason=f"EXPLICIT_CONSENT_POLICY_{consent_policy_version}",
        consent_id=consent_id,
    )

    return {
        "id": str(consent_id),
        "patient_id": str(patient_id),
        "provider": cleaned_provider,
        "purpose": cleaned_purpose,
        "status": "GRANTED",
        "consent_policy_version": consent_policy_version,
        "granted_at": now.isoformat(),
    }


async def revoke_cloud_consent(
    patient_id: UUID,
    provider: str,
    db: AsyncSession,
    actor_user_id: UUID,
    actor_role: str,
) -> Dict[str, Any]:
    """
    Revokes patient consent for cloud LLM processing with immediate effect.
    """
    if actor_role == "PATIENT":
        p_check = await db.execute(
            text("SELECT user_id FROM clinical.patients WHERE id = :pid"),
            {"pid": patient_id},
        )
        p_row = p_check.first()
        if not p_row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PATIENT_NOT_FOUND")
        if str(p_row[0]) != str(actor_user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="FORBIDDEN_PATIENT_SUBSTITUTION: Authenticated user is not the owner of this patient record.",
            )

    now = datetime.now(timezone.utc)
    res = await db.execute(
        text(
            """
            UPDATE clinical.patient_cloud_consents
            SET status = 'REVOKED',
                revoked_at = :now,
                updated_at = :now
            WHERE patient_id = :pid AND provider = :provider AND status = 'GRANTED'
            RETURNING id
            """
        ),
        {"pid": patient_id, "provider": provider, "now": now},
    )
    revoked_rows = res.fetchall()
    await db.commit()

    revoked_id = revoked_rows[0][0] if revoked_rows else None

    await log_consent_audit_event(
        db=db,
        action_category="CLOUD_CONSENT_REVOKED",
        patient_id=patient_id,
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        provider=provider,
        purpose="ALL_PURPOSES",
        outcome="REVOKED",
        reason="PATIENT_WITHDREW_CONSENT",
        consent_id=revoked_id,
    )

    return {
        "patient_id": str(patient_id),
        "provider": provider,
        "status": "REVOKED",
        "revoked_at": now.isoformat(),
        "revoked_count": len(revoked_rows),
    }


async def get_patient_cloud_consent(
    patient_id: UUID,
    provider: str,
    db: AsyncSession,
) -> Optional[Dict[str, Any]]:
    """
    Returns the latest consent status record for a given patient and provider.
    """
    res = await db.execute(
        text(
            """
            SELECT id, patient_id, provider, purpose, status,
                   consent_policy_version, granted_at, revoked_at, created_at
            FROM clinical.patient_cloud_consents
            WHERE patient_id = :pid AND provider = :provider
            ORDER BY created_at DESC
            LIMIT 1
            """
        ),
        {"pid": patient_id, "provider": provider},
    )
    row = res.mappings().first()
    if not row:
        return None

    return {
        "id": str(row["id"]),
        "patient_id": str(row["patient_id"]),
        "provider": row["provider"],
        "purpose": row["purpose"],
        "status": row["status"],
        "consent_policy_version": row["consent_policy_version"],
        "granted_at": row["granted_at"].isoformat() if row["granted_at"] else None,
        "revoked_at": row["revoked_at"].isoformat() if row["revoked_at"] else None,
        "is_active": bool(row["status"] == "GRANTED" and row["revoked_at"] is None),
    }
