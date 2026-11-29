"""
backend/app/routers/ai.py
Domain REST endpoints for the Phase 2 & Phase 3 Tri-Modal AI Suite:
- Runtime Status & Escalation Bell (`GET /api/v1/ai/runtime-status`, `POST /api/v1/ai/escalations/{id}/acknowledge`)
- ML-1 (`POST /api/v1/ai/ml/symptom-predict`)
- ML-2A (`POST /api/v1/ai/ml/ilpd-liver`)
- ML-3 (`POST /api/v1/ai/ml/india-outbreak-forecast` — Quantile Rate/100k vs Naive Persistence Baseline)
- DL-1 (`POST /api/v1/ai/dl/chest-xray` & `GET /api/v1/ai/dl/gradcam-image/{image_id}`)
- Hybrid RAG (`POST /api/v1/ai/rag/search`)
- LLM Structured Output Endpoints (LLM-1 through LLM-6)
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Annotated, Any, Dict, List, Literal, Optional, Tuple
from uuid import UUID
import logging

import numpy as np
from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Path as PathParam, Request, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger("ai_hms.routers.ai")

from backend.app.safety.percentage_leakage_validator import validate_no_prohibited_percentages

from backend.app.ai.dl_chest_xray import (
    DL1ChestXRayOutput,
    analyze_chest_xray_async,
    dl1_xray_engine,
)
from backend.app.ai.dl_medical_imaging import (
    MultiModalityImagingResult,
    analyze_medical_image_async,
    multi_modality_imaging_engine,
)
from backend.app.ai.multimodal_clinical_fusion import (
    MultimodalFusionRequest,
    MultimodalFusionResponse,
    run_multimodal_clinical_fusion,
)
from backend.app.ai.voice_whisper_stt import (
    MAX_AUDIO_BYTES,
    VoiceTranscriptionResult,
    transcribe_clinical_audio_async,
    whisper_stt_engine,
)
from backend.app.ai.job_manager import CPU_WORKER_COUNT, detect_compute_device
from backend.app.ai.llm_orchestrator import (
    AdminOutbreakReadinessOutput,
    ClinicalCopilotStructuredOutput,
    DoctorPrescriptionStructuredOutput,
    DoctorSoapStructuredOutput,
    NurseHandoverStructuredOutput,
    PatientTriageStructuredOutput,
    llm_orchestrator,
)
from backend.app.ai.ml_ilpd_liver_xgb import (
    ILPDFeatureInput,
    ML2AILPDOutput,
    ml2a_ilpd_engine,
    predict_ilpd_liver_async,
)
from backend.app.ai.ml_india_outbreak_xgb import (
    ML3OutbreakForecastOutput,
    forecast_india_outbreak_async,
)
from backend.app.ai.ml_symptom_xgb import (
    ML1SymptomPredictionOutput,
    ml1_symptom_engine,
    predict_symptom_disease_async,
)
from backend.app.ai.rag_hybrid import HybridRAGSearchResponse, hybrid_rag_search
from backend.app.safety.clinical_compiler import (
    StructuredDoctorSOAP,
    StructuredNurseHandover,
    StructuredPatientTriage,
    StructuredAdminReadiness,
    synthesize_clinical_contract,
    assemble_precomputed_context,
)

from backend.app.auth.dependencies import (
    check_clinician_patient_care_scope,
    enforce_clinician_care_scope,
    get_current_user,
    require_role,
)
from backend.app.auth.schemas import CareScopeContext, CurrentUser
from backend.app.config import settings
from backend.app.db.models.ai import ClinicalSecurityAuditLog
from backend.app.db.session import get_db
from backend.app.safety.triage_red_flags import (
    TriageRedFlagsInput,
    evaluate_triage_red_flags,
    UrgencyLevel,
)

router = APIRouter(prefix="/api/v1/ai", tags=["Tri-Modal AI Suite"])


class SymptomPredictRequest(BaseModel):
    symptoms: List[str] = Field(..., description="List of symptom codes from the 132-symptom catalog")
    top_k: int = Field(default=5, ge=1, le=41)
    apply_inference_dropout: bool = Field(default=False)


async def authorize_and_resolve_patient_id(
    body_patient_id: Optional[UUID],
    current_user: Any,
    db: AsyncSession,
    purpose: str,
    requested_provider: Optional[str] = None,
) -> Optional[UUID]:
    """
    SEC-003 Targeted Remediation: Patient Identity Authorization Guard.
    Ensures that:
    1. For PATIENT users: patient_id is derived strictly from authenticated user context.
       Attempting to substitute another patient's ID is rejected immediately (HTTP 403).
    2. For CLINICIAN users (DOCTOR, NURSE):
       If a patient_id is provided, verifies that:
       a) The patient exists in clinical.patients.
       b) The clinician is in active care-scope for that patient (or has active encounter/appointment).
       If out of care scope: raises HTTP 403.
    3. The verified patient_id is returned and used for all downstream consent and LLM execution.
    """
    user_role = getattr(current_user, "role", None)

    # 1. PATIENT Role: Enforce strict ownership / anti-BOLA
    if user_role == "PATIENT":
        auth_pid = getattr(current_user, "patient_id", None)
        if not auth_pid:
            res = await db.execute(
                text("SELECT id FROM clinical.patients WHERE user_id = :uid"),
                {"uid": current_user.id},
            )
            row = res.first()
            if row:
                auth_pid = row[0]
            else:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="PATIENT_PROFILE_NOT_FOUND: No clinical patient record linked to authenticated user.",
                )

        # If client attempted to pass another patient's ID, reject immediately
        if body_patient_id and str(body_patient_id) != str(auth_pid):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="FORBIDDEN_PATIENT_SUBSTITUTION: Authenticated patient cannot request AI processing using another patient's identifier.",
            )
        return auth_pid

    # 2. CLINICIAN Role (DOCTOR, NURSE)
    elif user_role in ("DOCTOR", "NURSE"):
        if not body_patient_id:
            return None

        # Verify patient exists
        p_res = await db.execute(
            text("SELECT id FROM clinical.patients WHERE id = :pid"),
            {"pid": body_patient_id},
        )
        if not p_res.first():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"CLOUD_CONSENT_REQUIRED: Patient '{body_patient_id}' not found in active clinical records.",
            )

        # Check clinician care-scope
        in_scope = False
        doctor_id = getattr(current_user, "doctor_id", None)

        if user_role == "DOCTOR":
            if not doctor_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="DOCTOR_PROFILE_NOT_LINKED: User account does not have a linked doctor profile.",
                )

            # 1. Active scheduled appointments
            appt = await db.execute(
                text("""
                    SELECT id FROM hospital.appointments
                    WHERE doctor_id = :did AND patient_id = :pid
                      AND status IN ('scheduled', 'confirmed', 'in_progress', 'arrived')
                    LIMIT 1
                """),
                {"did": doctor_id, "pid": body_patient_id},
            )
            if appt.first():
                in_scope = True

            # 2. Active clinical encounter
            if not in_scope:
                mr = await db.execute(
                    text("""
                        SELECT id FROM clinical.medical_records
                        WHERE doctor_id = :did AND patient_id = :pid
                          AND status IN ('draft', 'in_progress', 'active', 'admitted')
                        LIMIT 1
                    """),
                    {"did": doctor_id, "pid": body_patient_id},
                )
                if mr.first():
                    in_scope = True

        elif user_role == "NURSE":
            # Nurse requires finite active shift assignment connecting to this patient
            nurse_check = await db.execute(
                text("""
                    SELECT id FROM clinical.nurse_patient_assignments
                    WHERE nurse_user_id = :nid
                      AND patient_id = :pid
                      AND is_active = TRUE
                      AND shift_start <= CURRENT_TIMESTAMP
                      AND CURRENT_TIMESTAMP < shift_end
                    LIMIT 1
                """),
                {"nid": current_user.id, "pid": body_patient_id},
            )
            if nurse_check.first():
                in_scope = True

        if not in_scope:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CLINICIAN_CARE_SCOPE_VIOLATION: Clinician is not assigned to or in active care scope for this patient.",
            )

        return body_patient_id

    # 3. ADMIN Role: Prohibit administrative roles from patient-specific clinical AI
    elif user_role == "ADMIN":
        if body_patient_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="ADMIN_ROLE_PROHIBITED_FROM_CLINICAL_AI: Administrative roles are prohibited from invoking patient-specific clinical AI.",
            )
        return None

    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"UNAUTHORIZED_ROLE: Role '{user_role}' is not authorized for clinical AI processing.",
        )


class ChestXRayRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    image_id: UUID = Field(
        ...,
        description="UUID of a previously uploaded chest X-ray image record in imaging.medical_images.",
    )
    save_overlay: bool = Field(default=True)


class RAGSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="English or Hinglish clinical search query")
    top_k: int = Field(default=5, ge=1, le=20)


class LLMStructuredRequest(BaseModel):
    prompt: str = Field(..., min_length=1, description="Clinical context or query")
    use_rag: bool = Field(default=True, description="Whether to retrieve & hydrate citations via Hybrid RAG")
    rag_top_k: int = Field(default=5, ge=1, le=10)
    patient_pii: Optional[Dict[str, Optional[str]]] = Field(
        default=None,
        description="Optional patient PII fields (name, phone, address, abha_id) to scrub before cloud LLM calls",
    )
    patient_id: Optional[UUID] = Field(
        default=None,
        description="Patient UUID for cloud LLM consent verification",
    )
    requested_provider: Optional[Literal["ollama", "gemini"]] = Field(
        default=None,
        description="Explicit LLM provider request (defaults to local ollama)",
    )
    purpose: str = Field(
        default="CLINICAL_DECISION_SUPPORT",
        description="Clinical processing purpose",
    )


class IndiaOutbreakForecastRequest(BaseModel):
    state: str = Field(default="Maharashtra", description="Indian State/UT from clinical.india_disease_surveillance")
    disease: str = Field(default="Dengue", description="Disease from clinical.india_disease_surveillance")
    target_year: int = Field(default=2025, description="Target forecast year")
    horizon_years: Optional[int] = Field(default=2, ge=1, le=5)


class AdminOutbreakBriefRequest(BaseModel):
    prompt: Optional[str] = Field(
        default="Synthesize epidemiological outbreak analysis and hospital pharmacy readiness brief.",
        description="Public health briefing directive",
    )
    state: Optional[str] = Field(default="Maharashtra")
    disease: Optional[str] = Field(default="Dengue")
    candidate_icd10_codes: Optional[List[str]] = Field(
        default=None,
        description="Optional candidate ICD-10 codes to filter (e.g. ['A90', 'B54', 'A27'])",
    )
    requested_provider: Optional[Literal["ollama", "gemini"]] = None
    patient_pii: Optional[Dict[str, Optional[str]]] = None

    @field_validator("patient_pii")
    @classmethod
    def reject_patient_pii(cls, v: Optional[Dict[str, Optional[str]]]) -> Optional[Dict[str, Optional[str]]]:
        if v is not None and len(v) > 0:
            raise ValueError("Patient PII is strictly prohibited in public health surveillance requests.")
        return v

    @field_validator("prompt")
    @classmethod
    def validate_aggregate_prompt(cls, v: Optional[str]) -> Optional[str]:
        if not v:
            return v
        import re
        if re.search(r'(?:\+?91[\-\s]?)?[6-9]\d{9}', v) or re.search(r'\b\d{10}\b', v):
            raise ValueError("Individual patient phone numbers are strictly prohibited in public health surveillance requests.")
        if re.search(r'\b\d{2}-\d{4}-\d{4}-\d{4}\b', v) or re.search(r'\b\d{14}\b', v) or "abha" in v.lower():
            raise ValueError("ABHA IDs are strictly prohibited in public health surveillance requests.")
        if re.search(r'\bpatient\s+[A-Z][a-z]+', v) or "john doe" in v.lower():
            raise ValueError("Individual clinical patient evaluations are strictly prohibited in public health surveillance requests.")
        return v


class EscalationAcknowledgeRequest(BaseModel):
    patient_id: Optional[UUID] = None
    note: Optional[str] = None


class LockResolutionRequest(BaseModel):
    resolution_notes: str = Field(
        ...,
        min_length=15,
        description="Clinical resolution notes, minimum 15 characters, detailing casualty evaluation/stabilization.",
    )


@router.get(
    "/runtime-status",
    summary="Live AI runtime status, Cloud/Local provider indicator, and role-scoped emergency escalations",
)
async def get_ai_runtime_status(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> Dict[str, Any]:
    gemini_configured = bool(settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.strip())
    xray_status = dl1_xray_engine.get_readiness_status()

    base_payload = {
        "active_llm_provider": llm_orchestrator.active_provider,
        "default_llm_provider": "ollama",
        "cloud_llm_enabled": getattr(settings, "ENABLE_CLOUD_LLM", False),
        "cloud_egress_consent_enforced": True,
        "gemini_configured": gemini_configured,
        "gemini_model": settings.GEMINI_MODEL,
        "ollama_model": settings.OLLAMA_MODEL,
        "compute_device": detect_compute_device(),
        "cpu_workers": CPU_WORKER_COUNT,
        "chest_xray_model_available": dl1_xray_engine.is_available(),
        "chest_xray_status": xray_status,
        "ml1_symptom_model_available": ml1_symptom_engine.is_available(),
        "ml1_symptom_status": ml1_symptom_engine.get_readiness_status(),
        "ml2a_ilpd_model_available": ml2a_ilpd_engine.is_available(),
        "ml2a_ilpd_status": ml2a_ilpd_engine.get_readiness_status(),
    }

    # Role-based scoping for emergency escalation information
    user_role = current_user.role
    try:
        if user_role == "ADMIN":
            # Administrators receive operational counts for system monitoring, but ZERO patient identifiers or PHI.
            count_res = await db.execute(
                text("SELECT COUNT(*) FROM clinical.triage_escalations WHERE status = 'unacknowledged'")
            )
            total_count = count_res.scalar() or 0
            return {
                **base_payload,
                "unacknowledged_escalations_count": total_count,
                "escalations": [],  # Strictly redacted: no patient names, IDs, or clinical rules exposed to ADMIN
            }

        elif user_role == "DOCTOR":
            if not current_user.doctor_id:
                return {
                    **base_payload,
                    "unacknowledged_escalations_count": 0,
                    "escalations": [],
                }

            # Doctors receive unacknowledged escalations ONLY for patients within their active care scope
            esc_res = await db.execute(
                text(
                    """
                    SELECT e.id, e.patient_id, e.triggered_by_rule, e.urgency_level, e.status, e.created_at,
                           u.first_name, u.last_name
                    FROM clinical.triage_escalations e
                    JOIN clinical.patients p ON p.id = e.patient_id
                    JOIN auth.users u ON u.id = p.user_id
                    WHERE e.status = 'unacknowledged'
                      AND (
                        EXISTS (
                            SELECT 1 FROM hospital.appointments a
                            WHERE a.patient_id = e.patient_id AND a.doctor_id = :did
                              AND a.status IN ('scheduled', 'confirmed', 'in_progress', 'arrived')
                              AND a.status NOT IN ('cancelled', 'completed', 'no_show')
                        )
                        OR EXISTS (
                            SELECT 1 FROM clinical.medical_records mr
                            WHERE mr.patient_id = e.patient_id AND mr.doctor_id = :did
                              AND mr.status IN ('draft', 'in_progress', 'active', 'admitted')
                              AND mr.status NOT IN ('completed', 'closed', 'finalized', 'archived')
                        )
                      )
                    ORDER BY e.created_at DESC
                    LIMIT 10
                    """
                ),
                {"did": current_user.doctor_id},
            )
            escalations = [
                {
                    "id": str(r["id"]),
                    "patient_id": str(r["patient_id"]),
                    "patient_name": f"{r['first_name']} {r['last_name']}".strip(),
                    "triggered_by_rule": r["triggered_by_rule"],
                    "urgency_level": r["urgency_level"],
                    "status": r["status"],
                    "created_at": r["created_at"].isoformat() if r["created_at"] else None,
                }
                for r in esc_res.mappings().all()
            ]
            return {
                **base_payload,
                "unacknowledged_escalations_count": len(escalations),
                "escalations": escalations,
            }

        elif user_role == "NURSE":
            # Nurses receive unacknowledged escalations ONLY for patients with an authoritative assignment
            esc_res = await db.execute(
                text(
                    """
                    SELECT e.id, e.patient_id, e.triggered_by_rule, e.urgency_level, e.status, e.created_at,
                           u.first_name, u.last_name
                    FROM clinical.triage_escalations e
                    JOIN clinical.patients p ON p.id = e.patient_id
                    JOIN auth.users u ON u.id = p.user_id
                    WHERE e.status = 'unacknowledged'
                      AND EXISTS (
                        SELECT 1 FROM clinical.nurse_patient_assignments npa
                        WHERE npa.patient_id = e.patient_id
                          AND npa.nurse_user_id = :nid
                          AND npa.is_active = TRUE
                          AND npa.shift_start <= CURRENT_TIMESTAMP
                          AND (npa.shift_end IS NULL OR npa.shift_end > CURRENT_TIMESTAMP)
                      )
                    ORDER BY e.created_at DESC
                    LIMIT 10
                    """
                ),
                {"nid": current_user.id},
            )
            escalations = [
                {
                    "id": str(r["id"]),
                    "patient_id": str(r["patient_id"]),
                    "patient_name": f"{r['first_name']} {r['last_name']}".strip(),
                    "triggered_by_rule": r["triggered_by_rule"],
                    "urgency_level": r["urgency_level"],
                    "status": r["status"],
                    "created_at": r["created_at"].isoformat() if r["created_at"] else None,
                }
                for r in esc_res.mappings().all()
            ]
            return {
                **base_payload,
                "unacknowledged_escalations_count": len(escalations),
                "escalations": escalations,
            }
    except Exception as exc:
        logger.warning("Could not query triage escalations: %s", exc)

    return {
        **base_payload,
        "unacknowledged_escalations_count": 0,
        "escalations": [],
    }


@router.post(
    "/escalations/{escalation_id}/acknowledge",
    summary="Acknowledge an active emergency triage escalation",
)
@router.post(
    "/triage/escalation/{escalation_id}/acknowledge",
    summary="Acknowledge an active emergency triage escalation (canonical alias)",
)
async def acknowledge_triage_escalation(
    escalation_id: UUID,
    request: Request,
    body: Optional[EscalationAcknowledgeRequest] = None,
    break_glass_reason: Optional[str] = Header(None, alias="X-Break-Glass-Reason"),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> Dict[str, Any]:
    # 1. Require an explicitly authorized clinical role
    if current_user.role == "PATIENT":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="FORBIDDEN_ROLE: Patients are not authorized to acknowledge emergency triage escalations.",
        )
    if current_user.role == "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="FORBIDDEN_ROLE: Administrators are not authorized to acknowledge clinical emergency triage escalations.",
        )
    if current_user.role not in ("DOCTOR", "NURSE"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"FORBIDDEN_ROLE: Role '{current_user.role}' is not authorized to acknowledge emergency triage escalations.",
        )

    # 2. Load escalation record from database and verify state
    esc_res = await db.execute(
        text(
            """
            SELECT id, patient_id, status, triggered_by_rule, urgency_level
            FROM clinical.triage_escalations
            WHERE id = :eid
            """
        ),
        {"eid": escalation_id},
    )
    esc_row = esc_res.mappings().first()
    if not esc_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ESCALATION_NOT_FOUND: Emergency triage escalation '{escalation_id}' not found.",
        )

    actual_patient_id = esc_row["patient_id"]
    current_status = esc_row["status"]

    # Never trust patient_id from client body: if client provided one and it mismatches, reject immediately
    if body and body.patient_id and body.patient_id != actual_patient_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="FORBIDDEN_PATIENT_SUBSTITUTION: Client-supplied patient_id does not match escalation record.",
        )

    # Verify escalation is not already acknowledged
    if current_status == "acknowledged":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="ESCALATION_ALREADY_ACKNOWLEDGED: Emergency escalation has already been acknowledged.",
        )
    elif current_status != "unacknowledged":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"INVALID_ESCALATION_STATE: Escalation is already in '{current_status}' status.",
        )

    # 3. Verify requester's active care relationship or assigned clinical scope for actual_patient_id
    in_scope, is_break_glass = await check_clinician_patient_care_scope(
        patient_id=actual_patient_id,
        current_user=current_user,
        db=db,
        break_glass_reason=break_glass_reason,
    )
    if not in_scope:
        if current_user.role == "DOCTOR":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CLINICIAN_CARE_SCOPE_VIOLATION: Doctor has no active care relationship with this patient and no valid break-glass justification provided.",
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CLINICIAN_CARE_SCOPE_VIOLATION: Nurse has no active ward or OPD assignment for this patient and no valid break-glass justification provided.",
            )

    # 4. Atomic conditional update: only transitions if status is currently 'unacknowledged'
    now = datetime.now(timezone.utc)
    update_res = await db.execute(
        text(
            """
            UPDATE clinical.triage_escalations
            SET status = 'acknowledged',
                acknowledged_by = :uid,
                acknowledged_at = :now
            WHERE id = :eid AND status = 'unacknowledged'
            RETURNING id, patient_id
            """
        ),
        {
            "eid": escalation_id,
            "uid": current_user.id,
            "now": now,
        },
    )
    updated_row = update_res.mappings().first()
    if not updated_row:
        # A competing concurrent actor already acknowledged this escalation!
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="ESCALATION_ALREADY_ACKNOWLEDGED: Emergency escalation has already been acknowledged by a concurrent actor.",
        )

    cleaned_reason = break_glass_reason.strip() if break_glass_reason else None
    audit_entry = ClinicalSecurityAuditLog(
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        patient_id=actual_patient_id,
        action_category="BREAK_GLASS_ACK" if is_break_glass else "EMERGENCY_ACKNOWLEDGE",
        resource_table="clinical.triage_escalations",
        resource_id=escalation_id,
        justification=cleaned_reason if is_break_glass else "IN_CARE_SCOPE",
        ip_address=request.client.host if request.client else None,
    )
    db.add(audit_entry)
    await db.commit()

    # 5. Distributed-lock lifecycle integrity
    # An acknowledgement of a committed escalation releases the committed circuit-breaker lock,
    # but NEVER releases a PERSISTENCE_FAILED lock (which requires clinical casualty resolution).
    from backend.app.safety.emergency_escalation import emergency_circuit_breaker_registry
    from backend.app.safety.distributed_emergency_lock import distributed_emergency_lock_store

    lock_released = False
    active_lock = await distributed_emergency_lock_store.get_active_lock(actual_patient_id, db=db)
    if active_lock:
        is_pf = active_lock.get("persistence_failed", False) or active_lock.get("lifecycle_status") == "PERSISTENCE_FAILED"
        if not is_pf:
            emergency_circuit_breaker_registry.release_lock(actual_patient_id)
            lock_released = await distributed_emergency_lock_store.release_lock(
                actual_patient_id,
                resolved_by=current_user.id,
                reason=f"Emergency acknowledged by {current_user.role} {current_user.id}",
                db=db,
            )
        else:
            logger.warning(
                "[CLIN-001/SAFETY] Patient %s has an active PERSISTENCE_FAILED emergency lock. Retaining lock after DB acknowledgement.",
                actual_patient_id,
            )

    return {
        "id": str(escalation_id),
        "patient_id": str(actual_patient_id),
        "status": "acknowledged",
        "acknowledged_by": str(current_user.id),
        "acknowledged_at": now.isoformat(),
        "circuit_breaker_lock_released": lock_released,
        "is_break_glass": is_break_glass,
    }


@router.post(
    "/emergency-locks/{patient_id}/resolve",
    summary="Clinically resolve an emergency circuit-breaker lock",
)
async def resolve_emergency_circuit_breaker_lock(
    patient_id: UUID,
    request: Request,
    body: LockResolutionRequest,
    break_glass_reason: Optional[str] = Header(None, alias="X-Break-Glass-Reason"),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    Authorized clinical resolution endpoint for emergency circuit-breaker locks
    (including persistence-failure locks).
    Requires a clinician role (DOCTOR or NURSE), verified care relationship / nurse assignment,
    and documented clinical resolution notes.
    """
    if current_user.role not in ("DOCTOR", "NURSE"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"FORBIDDEN_ROLE: Role '{current_user.role}' is not authorized to clinically resolve emergency circuit-breaker locks.",
        )

    # 1. Require meaningful clinical resolution notes (Requirement E.4)
    notes = body.resolution_notes.strip() if body and body.resolution_notes else ""
    if len(notes) < 15 or len(set(notes.lower().replace(" ", ""))) < 5:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="INVALID_RESOLUTION_NOTES: Meaningful clinical resolution notes (minimum 15 non-repetitive characters) are required to resolve an emergency lock.",
        )

    # 2. Verify doctor's active care relationship or nurse's actual assignment (Requirement E.2)
    in_scope, is_break_glass = await check_clinician_patient_care_scope(
        patient_id=patient_id,
        current_user=current_user,
        db=db,
        break_glass_reason=break_glass_reason,
    )
    if not in_scope:
        detail_msg = (
            "CLINICIAN_CARE_SCOPE_VIOLATION: Doctor has no active care relationship with this patient and no valid break-glass justification provided."
            if current_user.role == "DOCTOR"
            else "CLINICIAN_CARE_SCOPE_VIOLATION: Nurse has no active assignment for this patient and no valid break-glass justification provided."
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail_msg,
        )

    from backend.app.safety.emergency_escalation import emergency_circuit_breaker_registry
    from backend.app.safety.distributed_emergency_lock import distributed_emergency_lock_store

    # 3. Load authoritative lock from shared store (with fail-closed on storage outage) (Requirement E.3 & E.9)
    try:
        active_lock = await distributed_emergency_lock_store.get_active_lock(patient_id, db=db)
    except Exception as e:
        logger.error(f"[LOCK-RES-ERR] Error accessing shared lock store for patient {patient_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="LOCK_STORE_UNAVAILABLE: Unable to access shared emergency lock store. Fail-closed lock remains active.",
        )

    is_mem_locked = emergency_circuit_breaker_registry.is_locked(patient_id)
    if not active_lock and not is_mem_locked:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="NO_ACTIVE_LOCK: No active emergency circuit-breaker lock found for this patient.",
        )

    # 4. Release lock in shared store and verify actual result (Requirement E.6 & E.7)
    try:
        dist_released = await distributed_emergency_lock_store.release_lock(
            patient_id=patient_id,
            resolved_by=current_user.id,
            reason=notes,
            db=db,
        )
    except Exception as e:
        logger.error(f"[LOCK-RES-ERR] Error releasing lock in shared store: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="LOCK_RELEASE_FAILED: Failed to release distributed lock in shared store. Lock remains active.",
        )

    if not dist_released and active_lock:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="LOCK_RELEASE_FAILED: Distributed lock release returned false. Lock remains active.",
        )

    # Release in-memory registry
    emergency_circuit_breaker_registry.release_lock(patient_id)

    # 5. Record immutable audit log transactionally (Requirement E.8)
    try:
        audit_entry = ClinicalSecurityAuditLog(
            actor_user_id=current_user.id,
            actor_role=current_user.role,
            patient_id=patient_id,
            action_category="BREAK_GLASS_RESOLVE" if is_break_glass else "CIRCUIT_BREAKER_RESOLVE",
            resource_table="clinical.emergency_circuit_breaker_locks",
            resource_id=patient_id,
            justification=notes,
            ip_address=request.client.host if request.client else None,
        )
        db.add(audit_entry)
        await db.commit()
    except Exception as e:
        logger.critical(f"[LOCK-RES-CRIT] DB failure during resolution audit commit for patient {patient_id}: {e}")
        await db.rollback()
        # Restore lock for safety (Requirement E.9 fail-closed)
        await distributed_emergency_lock_store.register_lock(
            patient_id=patient_id,
            reason="EMERGENCY_LOCK_RESTORED_ON_DB_FAILURE",
            event_id=patient_id,
            persistence_failed=True,
            lifecycle_status="PERSISTENCE_FAILED",
            db=db,
        )
        emergency_circuit_breaker_registry.register_lock(
            patient_id=patient_id,
            reason="EMERGENCY_LOCK_RESTORED_ON_DB_FAILURE",
            escalation_id=patient_id,
            persistence_failed=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AUDIT_COMMIT_FAILED: Failed to commit audit trail during resolution. Emergency lock restored for safety.",
        )

    return {
        "patient_id": str(patient_id),
        "status": "resolved",
        "resolved_by": str(current_user.id),
        "resolution_notes": notes,
        "is_break_glass": is_break_glass,
        "resolved_at": datetime.now(timezone.utc).isoformat(),
    }


MAX_XRAY_FILE_BYTES = 20 * 1024 * 1024  # 20 MB cap


def _is_link_or_junction(path: Path) -> bool:
    return path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())


async def _authorize_and_load_xray_record(
    image_id: UUID,
    request: Request,
    db: AsyncSession,
    current_user: CurrentUser,
) -> Tuple[Any, CareScopeContext]:
    """
    Shared BOLA + RBAC + care-scope guard for chest X-ray AI and Grad-CAM overlay endpoints:
    1. Only DOCTOR and NURSE roles allowed (403 otherwise).
    2. Loads imaging.medical_images row by image_id; derives patient_id exclusively from DB row.
    3. Enforces header-only break-glass care scope via enforce_clinician_care_scope(..., allow_query_fallback=False).
    4. Returns uniform 404 IMAGE_NOT_FOUND for missing rows or plain out-of-scope access (no existence oracle),
       while preserving 403 when an invalid X-Break-Glass-Reason header was explicitly supplied.
    """
    if current_user.role not in ("DOCTOR", "NURSE"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="FORBIDDEN_ROLE: Only doctors and nurses are authorized for chest X-ray AI resources.",
        )

    img_res = await db.execute(
        text("SELECT id, patient_id, file_uri FROM imaging.medical_images WHERE id = :iid"),
        {"iid": image_id},
    )
    img_row = img_res.mappings().first()
    if not img_row:
        logger.warning("[DL-001] Image record not found for image_id=%s", image_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="IMAGE_NOT_FOUND",
        )

    patient_id = img_row["patient_id"]
    header_bg = request.headers.get("X-Break-Glass-Reason")
    try:
        care_scope = await enforce_clinician_care_scope(
            patient_id=patient_id,
            request=request,
            break_glass_reason=header_bg,
            current_user=current_user,
            db=db,
            allow_query_fallback=False,
        )
    except HTTPException as exc:
        if exc.status_code == status.HTTP_403_FORBIDDEN and header_bg is None:
            logger.warning("[DL-001] Care-scope denial masked as IMAGE_NOT_FOUND for image_id=%s", image_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="IMAGE_NOT_FOUND",
            ) from exc
        raise

    return img_row, care_scope


def _resolve_confined_xray_path(file_uri: Optional[str], image_id: UUID) -> Path:
    """
    Confines a DB-stored relative file_uri to either:
    - settings.IMAGE_UPLOADS_DIR / "xrays" (for uploads/xrays/... or relative xray files)
    - settings.DATA_MOUNT_DIR / "datasets" (for legacy seeded V028 datasets/... rows)
    Rejects absolute paths, drive letters, URI schemes, '..' segments, symlinks (on unresolved
    candidate and every parent below root), non-regular files, and files > 20 MB with 404 IMAGE_NOT_FOUND.
    """
    if not file_uri or not isinstance(file_uri, str):
        logger.warning("[DL-001] Empty file_uri rejected for image_id=%s", image_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")

    raw = file_uri.strip()
    if not raw or "://" in raw or "\x00" in raw:
        logger.warning("[DL-001] Unsupported URI format rejected for image_id=%s", image_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")

    if (
        raw.startswith(("/", "\\"))
        or PurePosixPath(raw).is_absolute()
        or PureWindowsPath(raw).is_absolute()
        or (len(raw) >= 2 and raw[1] == ":")
    ):
        logger.warning("[DL-001] Absolute file_uri rejected for image_id=%s", image_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")

    parts = [p for p in raw.replace("\\", "/").split("/") if p]
    if not parts or ".." in parts or "." in parts:
        logger.warning("[DL-001] Traversal segment rejected for image_id=%s", image_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")

    uploads_root = Path(settings.IMAGE_UPLOADS_DIR).resolve()
    xrays_root_unresolved = uploads_root / "xrays"
    datasets_root_unresolved = Path(settings.DATA_MOUNT_DIR).resolve() / "datasets"
    if _is_link_or_junction(xrays_root_unresolved) or _is_link_or_junction(datasets_root_unresolved):
        logger.warning("[DL-001] Root directory symlink rejected for image_id=%s", image_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")
    xrays_root = xrays_root_unresolved.resolve()
    datasets_root = datasets_root_unresolved.resolve()

    if parts[0] == "datasets":
        target_root = datasets_root
        rel_parts = parts[1:]
    else:
        target_root = xrays_root
        if len(parts) >= 3 and parts[0] == "data" and parts[1] == "uploads" and parts[2] == "xrays":
            rel_parts = parts[3:]
        elif len(parts) >= 2 and parts[0] == "uploads" and parts[1] == "xrays":
            rel_parts = parts[2:]
        elif parts[0] == "xrays":
            rel_parts = parts[1:]
        else:
            rel_parts = parts

    if not rel_parts:
        logger.warning("[DL-001] Missing relative filename for image_id=%s", image_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")

    # Reject symlinks on the unresolved candidate and every parent below target_root
    cur = target_root
    for segment in rel_parts:
        cur = cur / segment
        if _is_link_or_junction(cur):
            logger.warning("[DL-001] Symlink rejected for image_id=%s", image_id)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")

    try:
        resolved = cur.resolve(strict=True)
    except (FileNotFoundError, OSError, RuntimeError):
        logger.warning("[DL-001] Stored file missing or unreadable for image_id=%s", image_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")

    if not resolved.is_relative_to(target_root) or not resolved.is_file():
        logger.warning("[DL-001] Confinement check failed for image_id=%s", image_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")

    try:
        file_size = resolved.stat().st_size
    except OSError:
        logger.warning("[DL-001] Stat failed for image_id=%s", image_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")

    if file_size > MAX_XRAY_FILE_BYTES:
        logger.warning("[DL-001] Oversize image rejected (%d bytes) for image_id=%s", file_size, image_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")

    return resolved


@router.get(
    "/dl/gradcam-image/{image_id}",
    summary="Serve generated fp32 Grad-CAM overlay PNG image (authenticated, care-scope enforced)",
)
async def serve_gradcam_overlay_image(
    image_id: Annotated[UUID, PathParam(...)],
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(require_role(["DOCTOR", "NURSE"])),
) -> FileResponse:
    img_row, care_scope = await _authorize_and_load_xray_record(
        image_id=image_id,
        request=request,
        db=db,
        current_user=current_user,
    )

    uploads_root = Path(settings.IMAGE_UPLOADS_DIR).resolve()
    gradcam_root_unresolved = uploads_root / "gradcam"
    if _is_link_or_junction(gradcam_root_unresolved):
        logger.warning("[DL-001] Overlay root symlink rejected for image_id=%s", image_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")
    gradcam_root = gradcam_root_unresolved.resolve()
    overlay_candidate = gradcam_root_unresolved / f"{image_id}.png"
    if _is_link_or_junction(overlay_candidate):
        logger.warning("[DL-001] Overlay symlink rejected for image_id=%s", image_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")

    try:
        overlay_path = overlay_candidate.resolve(strict=True)
    except (FileNotFoundError, OSError, RuntimeError):
        logger.warning("[DL-001] Overlay file missing for image_id=%s", image_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")

    if not overlay_path.is_relative_to(gradcam_root) or not overlay_path.is_file():
        logger.warning("[DL-001] Overlay confinement check failed for image_id=%s", image_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")

    audit_entry = ClinicalSecurityAuditLog(
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        patient_id=img_row["patient_id"],
        action_category="XRAY_OVERLAY_READ",
        resource_table="imaging.medical_images",
        resource_id=image_id,
        justification=care_scope.break_glass_reason if care_scope.is_break_glass else "IN_CARE_SCOPE",
        ip_address=request.client.host if request.client else None,
    )
    db.add(audit_entry)
    await db.commit()

    return FileResponse(
        str(overlay_path),
        media_type="image/png",
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post(
    "/ml/symptom-predict",
    response_model=ML1SymptomPredictionOutput,
    summary="ML-1: 41-class XGBoost symptom classifier with 25% dropout & Log-Odds TreeSHAP",
)
async def run_ml1_symptom_classifier(
    body: SymptomPredictRequest,
    current_user: CurrentUser = Depends(require_role(["DOCTOR", "NURSE", "ADMIN"])),
) -> ML1SymptomPredictionOutput:
    return await predict_symptom_disease_async(
        symptoms=body.symptoms,
        top_k=body.top_k,
        apply_inference_dropout=body.apply_inference_dropout,
    )


@router.post(
    "/ml/expanded-differential",
    summary="ML-1B: Expanded 190+ Disease Differential (DDXPlus + Columbia DBMI NYP EHR + ML-1 Catalog)",
)
async def run_expanded_disease_differential(
    body: SymptomPredictRequest,
    current_user: CurrentUser = Depends(require_role(["DOCTOR", "NURSE", "ADMIN"])),
):
    from backend.app.ai.ml_expanded_differential import predict_expanded_differential_async

    return await predict_expanded_differential_async(
        symptoms=body.symptoms,
        top_k=body.top_k,
    )


@router.post(
    "/ml/ilpd-liver",
    response_model=ML2AILPDOutput,
    summary="ML-2A: Indian ILPD 10-feature liver model with OOD Acute Febrile Guard & TreeSHAP",
)
async def run_ml2a_ilpd_liver(
    body: ILPDFeatureInput,
    current_user: CurrentUser = Depends(require_role(["DOCTOR", "NURSE", "ADMIN"])),
) -> ML2AILPDOutput:
    return await predict_ilpd_liver_async(body)


@router.post(
    "/ml/india-outbreak-forecast",
    response_model=ML3OutbreakForecastOutput,
    summary="ML-3: Annual State Incidence Rate per 100k Quantile Forecaster (5th-95th) vs Naive Persistence Baseline",
)
async def run_ml3_india_outbreak_forecast(
    body: IndiaOutbreakForecastRequest,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(require_role(["DOCTOR", "NURSE", "ADMIN"])),
) -> ML3OutbreakForecastOutput:
    """
    Executes ML-3 XGBoost 3-Quantile Forecaster (alphas 0.05, 0.50, 0.95) on CPU thread pool
    benchmarked against Naive Persistence Baseline with Composite Surge Tier categorization.
    """
    return await forecast_india_outbreak_async(
        state=body.state,
        disease=body.disease,
        target_year=body.target_year or 2025,
        db=db,
    )


@router.post(
    "/dl/chest-xray",
    response_model=DL1ChestXRayOutput,
    summary="DL-1: DenseNet-121 (NORMAL vs PNEUMONIA) + torch.float32 Grad-CAM on features.denseblock4",
)
async def run_dl1_chest_xray(
    body: ChestXRayRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(require_role(["DOCTOR", "NURSE"])),
) -> DL1ChestXRayOutput:
    img_row, care_scope = await _authorize_and_load_xray_record(
        image_id=body.image_id,
        request=request,
        db=db,
        current_user=current_user,
    )

    resolved_path = _resolve_confined_xray_path(img_row["file_uri"], body.image_id)
    try:
        image_bytes = resolved_path.read_bytes()
    except OSError:
        logger.warning("[DL-001] Failed reading bytes for image_id=%s", body.image_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")

    overlay_output_path: Optional[str] = None
    if body.save_overlay:
        uploads_root = Path(settings.IMAGE_UPLOADS_DIR).resolve()
        gradcam_dir_unresolved = uploads_root / "gradcam"
        if _is_link_or_junction(gradcam_dir_unresolved):
            logger.warning("[DL-001] Overlay root symlink rejected for image_id=%s", body.image_id)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")
        gradcam_dir = gradcam_dir_unresolved.resolve()
        gradcam_dir.mkdir(parents=True, exist_ok=True)
        overlay_candidate = gradcam_dir_unresolved / f"{body.image_id}.png"
        if _is_link_or_junction(overlay_candidate):
            logger.warning("[DL-001] Overlay target symlink rejected for image_id=%s", body.image_id)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IMAGE_NOT_FOUND")
        overlay_output_path = str(overlay_candidate)

    result = await analyze_chest_xray_async(
        image_bytes=image_bytes,
        save_overlay=body.save_overlay,
        overlay_output_path=overlay_output_path,
        image_id=str(body.image_id),
    )

    # Audit log for successful inference (no paths or image content logged)
    audit_entry = ClinicalSecurityAuditLog(
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        patient_id=img_row["patient_id"],
        action_category="XRAY_INFERENCE",
        resource_table="imaging.medical_images",
        resource_id=body.image_id,
        justification=care_scope.break_glass_reason if care_scope.is_break_glass else "IN_CARE_SCOPE",
        ip_address=request.client.host if request.client else None,
    )
    db.add(audit_entry)
    await db.commit()

    # Never expose server filesystem paths in the HTTP response body
    safe_overlay_url = f"/api/v1/ai/dl/gradcam-image/{body.image_id}" if body.save_overlay else None
    if isinstance(result, dict):
        return {
            **result,
            "overlay_path": safe_overlay_url if result.get("overlay_path") else None,
            "heatmap_overlay_path": safe_overlay_url if result.get("heatmap_overlay_path") else None,
        }
    if isinstance(result, DL1ChestXRayOutput):
        return result.model_copy(
            update={
                "overlay_path": safe_overlay_url if result.overlay_path else None,
                "heatmap_overlay_path": safe_overlay_url if result.heatmap_overlay_path else None,
            }
        )
    return result


async def require_clinical_llm_role(
    current_user: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    """
    Enforces that only DOCTOR and NURSE roles can invoke clinical-only LLM endpoints
    (/llm/soap-brief, /llm/parse-prescription, /llm/nurse-handover).
    Rejects ADMIN with ADMIN_ROLE_PROHIBITED_FROM_CLINICAL_AI and rejects PATIENT
    or any other non-clinical role with HTTP 403.
    """
    if current_user.role == "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="ADMIN_ROLE_PROHIBITED_FROM_CLINICAL_AI: Administrative roles are prohibited from invoking patient-specific clinical AI.",
        )
    if current_user.role not in ("DOCTOR", "NURSE"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"INSUFFICIENT_PERMISSIONS: Required one of ['DOCTOR', 'NURSE'], got {current_user.role}",
        )
    return current_user


@router.post(
    "/rag/search",
    response_model=HybridRAGSearchResponse,
    summary="Two-Stage Hybrid RAG: Hinglish normalization -> GIN FTS + OR-backoff -> 768d vector dot-product re-rank",
)
async def run_hybrid_rag_search(
    body: RAGSearchRequest,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(require_role(["DOCTOR", "NURSE", "ADMIN"])),
) -> HybridRAGSearchResponse:
    resp = await hybrid_rag_search(query=body.query, top_k=body.top_k, db=db)
    if resp.rag_status == "UNAVAILABLE":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=resp.error_message or "Hybrid RAG retrieval service unavailable.",
        )
    return resp


@router.post(
    "/llm/soap-brief",
    response_model=DoctorSoapStructuredOutput,
    summary="LLM-1: Doctor RAG SOAP & Differential Brief with server-side citation hydration",
)
async def run_llm1_soap_brief(
    body: LLMStructuredRequest,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(require_clinical_llm_role),
) -> DoctorSoapStructuredOutput:
    verified_patient_id = await authorize_and_resolve_patient_id(
        body_patient_id=body.patient_id,
        current_user=current_user,
        db=db,
        purpose=body.purpose or "CLINICAL_DECISION_SUPPORT",
        requested_provider=body.requested_provider,
    )
    rag_docs = []
    if body.use_rag:
        rag_res = await hybrid_rag_search(query=body.prompt, top_k=body.rag_top_k, db=db)
        rag_docs = [c.model_dump() for c in rag_res.top_k_results]

    return await llm_orchestrator.generate_structured(
        prompt=body.prompt,
        response_schema=DoctorSoapStructuredOutput,
        rag_candidates=rag_docs,
        patient_pii=body.patient_pii,
        patient_id=verified_patient_id,
        requested_provider=body.requested_provider,
        purpose=body.purpose or "CLINICAL_DECISION_SUPPORT",
        db=db,
        actor_user_id=getattr(current_user, "id", None),
        actor_role=getattr(current_user, "role", None),
    )


@router.post(
    "/llm/parse-prescription",
    response_model=DoctorPrescriptionStructuredOutput,
    summary="LLM-2: Doctor Dictation to Structured Prescription Parser",
)
async def run_llm2_parse_prescription(
    body: LLMStructuredRequest,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(require_clinical_llm_role),
) -> DoctorPrescriptionStructuredOutput:
    verified_patient_id = await authorize_and_resolve_patient_id(
        body_patient_id=body.patient_id,
        current_user=current_user,
        db=db,
        purpose=body.purpose or "PRESCRIPTION_PARSING",
        requested_provider=body.requested_provider,
    )
    # Provide active formulary catalog so LLM-2 or fallback maps real pharmacy.medications UUIDs
    form_res = await db.execute(
        text(
            """
            SELECT id, name, generic_name, drug_class, strength
            FROM pharmacy.medications
            WHERE is_active = TRUE
            """
        )
    )
    formulary_rows = [dict(r) for r in form_res.mappings().all()]
    formulary_text = "\n".join(
        f"- UUID: {r['id']} | Generic: {r['generic_name']} | Name: {r['name']} | Class: {r['drug_class']}"
        for r in formulary_rows
    )
    enriched_prompt = f"{body.prompt}\n\n=== ACTIVE HOSPITAL FORMULARY ===\n{formulary_text}"

    res = await llm_orchestrator.generate_structured(
        prompt=enriched_prompt,
        response_schema=DoctorPrescriptionStructuredOutput,
        patient_pii=body.patient_pii,
        patient_id=verified_patient_id,
        requested_provider=body.requested_provider,
        purpose=body.purpose or "PRESCRIPTION_PARSING",
        db=db,
        actor_user_id=getattr(current_user, "id", None),
        actor_role=getattr(current_user, "role", None),
    )

    # Ensure raw_drug_mention matches against live pharmacy.medications if LLM left matched_medication_id empty
    for item in res.medications:
        if not item.matched_medication_id:
            mention_lower = item.raw_drug_mention.lower()
            for r in formulary_rows:
                g_name = str(r["generic_name"] or "").lower()
                b_name = str(r["name"] or "").lower()
                if (g_name and g_name in mention_lower) or (b_name and b_name in mention_lower):
                    item.matched_medication_id = str(r["id"])
                    break

    return res


@router.post(
    "/llm/triage-structured",
    response_model=PatientTriageStructuredOutput,
    summary="LLM-3: Patient Triage Structured Output with server-hydrated citations",
)
async def run_llm3_patient_triage(
    body: LLMStructuredRequest,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(require_role(["PATIENT", "DOCTOR", "NURSE", "ADMIN"])),
) -> PatientTriageStructuredOutput:
    verified_patient_id = await authorize_and_resolve_patient_id(
        body_patient_id=body.patient_id,
        current_user=current_user,
        db=db,
        purpose=body.purpose or "CLINICAL_TRIAGE",
        requested_provider=body.requested_provider,
    )
    rag_docs = []
    if body.use_rag:
        rag_res = await hybrid_rag_search(query=body.prompt, top_k=body.rag_top_k, db=db)
        rag_docs = [c.model_dump() for c in rag_res.top_k_results]

    return await llm_orchestrator.generate_structured(
        prompt=body.prompt,
        response_schema=PatientTriageStructuredOutput,
        rag_candidates=rag_docs,
        patient_pii=body.patient_pii,
        patient_id=verified_patient_id,
        requested_provider=body.requested_provider,
        purpose=body.purpose or "CLINICAL_TRIAGE",
        db=db,
        actor_user_id=getattr(current_user, "id", None),
        actor_role=getattr(current_user, "role", None),
    )


@router.post(
    "/llm/nurse-handover",
    response_model=NurseHandoverStructuredOutput,
    summary="LLM-4: Nurse SBAR Handover & Pre-Consultation Intake Checklist",
)
async def run_llm4_nurse_handover(
    body: LLMStructuredRequest,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(require_clinical_llm_role),
) -> NurseHandoverStructuredOutput:
    verified_patient_id = await authorize_and_resolve_patient_id(
        body_patient_id=body.patient_id,
        current_user=current_user,
        db=db,
        purpose=body.purpose or "NURSE_HANDOVER",
        requested_provider=body.requested_provider,
    )
    return await llm_orchestrator.generate_structured(
        prompt=body.prompt,
        response_schema=NurseHandoverStructuredOutput,
        patient_pii=body.patient_pii,
        patient_id=verified_patient_id,
        requested_provider=body.requested_provider,
        purpose=body.purpose or "NURSE_HANDOVER",
        db=db,
        actor_user_id=getattr(current_user, "id", None),
        actor_role=getattr(current_user, "role", None),
    )


@router.post(
    "/llm/admin-outbreak-brief",
    response_model=AdminOutbreakReadinessOutput,
    summary="LLM-5: Admin Outbreak & NLEM Pharmacy Readiness Brief grounded in SQL OPD counts and pharmacy inventory",
)
async def run_llm5_admin_brief(
    body: AdminOutbreakBriefRequest,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(require_role(["ADMIN"])),
) -> AdminOutbreakReadinessOutput:
    # 1. Deterministic SQL: verified OPD visit counts for candidate ICD-10 codes in last 30 days
    codes = body.candidate_icd10_codes or ["A90", "B54", "A27", "A01", "233604007", "10509002"]
    opd_res = await db.execute(
        text(
            """
            SELECT diagnosis_code, diagnosis_name, COUNT(*) AS verified_count
            FROM clinical.diagnoses
            WHERE (diagnosis_code = ANY(:codes) OR diagnosis_name ILIKE '%Dengue%' OR diagnosis_name ILIKE '%Malaria%')
              AND (diagnosed_at >= CURRENT_DATE - INTERVAL '30 days' OR status = 'active')
            GROUP BY diagnosis_code, diagnosis_name
            ORDER BY verified_count DESC
            """
        ),
        {"codes": codes},
    )
    opd_rows = opd_res.mappings().all()
    if not opd_rows:
        opd_res = await db.execute(
            text(
                """
                SELECT diagnosis_code, diagnosis_name, COUNT(*) AS verified_count
                FROM clinical.diagnoses
                WHERE status = 'active'
                GROUP BY diagnosis_code, diagnosis_name
                ORDER BY verified_count DESC
                LIMIT 8
                """
            )
        )
        opd_rows = opd_res.mappings().all()

    # 2. Deterministic SQL: current batch stock from pharmacy.medication_inventory
    stock_res = await db.execute(
        text(
            """
            SELECT m.name AS medication_name, m.generic_name, i.batch_number,
                   i.quantity, i.unit, i.expiry_date, i.reorder_threshold
            FROM pharmacy.medication_inventory i
            JOIN pharmacy.medications m ON m.id = i.medication_id
            ORDER BY i.expiry_date ASC, i.quantity ASC
            LIMIT 10
            """
        )
    )
    stock_rows = stock_res.mappings().all()

    sql_counts = [
        f"{r['diagnosis_name']} ({r['diagnosis_code']}): {r['verified_count']} verified OPD cases"
        for r in opd_rows
    ]
    sql_stock = [
        f"Batch {r['batch_number']} - {r['medication_name']} ({r['quantity']} {r['unit']}, Exp: {r['expiry_date']}, Reorder Threshold: {r['reorder_threshold']})"
        for r in stock_rows
    ]

    sql_ground_truth_opd = "\n".join([f"- {c}" for c in sql_counts]) if sql_counts else "- Active OPD baseline"
    sql_ground_truth_inv = "\n".join([f"- {s}" for s in sql_stock]) if sql_stock else "- Inventory baseline"

    grounded_prompt = (
        f"{body.prompt or 'Synthesize epidemiological outbreak analysis and hospital readiness brief.'}\n\n"
        f"=== DETERMINISTIC SQL VERIFIED OPD ENCOUNTER COUNTS (LAST 30 DAYS GROUND TRUTH) ===\n"
        f"{sql_ground_truth_opd}\n\n"
        f"=== DETERMINISTIC SQL CURRENT PHARMACY BATCH INVENTORY (GROUND TRUTH) ===\n"
        f"{sql_ground_truth_inv}"
    )

    out = await llm_orchestrator.generate_structured(
        prompt=grounded_prompt,
        response_schema=AdminOutbreakReadinessOutput,
        patient_pii=body.patient_pii,
        patient_id=None,
        requested_provider=body.requested_provider,
        purpose="PUBLIC_HEALTH_EPIDEMIOLOGY",
        db=db,
        actor_user_id=getattr(current_user, "id", None),
        actor_role=getattr(current_user, "role", None),
    )

    # Enforce exact citation of verified SQL counts without hallucination
    opd_summary_str = "; ".join(sql_counts[:4]) if sql_counts else "Verified active hospital OPD baseline"
    if not any(str(r["verified_count"]) in out.opd_burden_interpretation for r in opd_rows) or (
        opd_rows and str(opd_rows[0]["verified_count"]) not in out.opd_burden_interpretation
    ):
        out.opd_burden_interpretation = (
            f"[SQL Verified OPD Counts: {opd_summary_str}] {out.opd_burden_interpretation}"
        )

    # Ensure priority reorder list includes near-expiry or low stock batches from SQL
    if stock_rows and not out.priority_nlem_batches_to_reorder:
        out.priority_nlem_batches_to_reorder = [
            f"{r['medication_name']} (Batch {r['batch_number']}, Qty: {r['quantity']})"
            for r in stock_rows[:3]
        ]

    return out


@router.post(
    "/llm/copilot",
    response_model=ClinicalCopilotStructuredOutput,
    summary="LLM-6: Universal Role Clinical Copilot with server-side citation hydration",
)
async def run_llm6_copilot(
    body: LLMStructuredRequest,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(require_role(["PATIENT", "DOCTOR", "NURSE", "ADMIN"])),
) -> ClinicalCopilotStructuredOutput:
    verified_patient_id = await authorize_and_resolve_patient_id(
        body_patient_id=body.patient_id,
        current_user=current_user,
        db=db,
        purpose=body.purpose or "CLINICAL_COPILOT",
        requested_provider=body.requested_provider,
    )
    rag_docs = []
    if body.use_rag:
        rag_res = await hybrid_rag_search(query=body.prompt, top_k=body.rag_top_k, db=db)
        rag_docs = [c.model_dump() for c in rag_res.top_k_results]

    return await llm_orchestrator.generate_structured(
        prompt=body.prompt,
        response_schema=ClinicalCopilotStructuredOutput,
        rag_candidates=rag_docs,
        patient_pii=body.patient_pii,
        patient_id=verified_patient_id,
        requested_provider=body.requested_provider,
        purpose=body.purpose or "CLINICAL_COPILOT",
        db=db,
        actor_user_id=getattr(current_user, "id", None),
        actor_role=getattr(current_user, "role", None),
    )


# ============================================================================
# Deterministic Clinical Compiler Endpoints
# "Pre-Compute -> Strict Pydantic v2 Contract -> Fail-Closed Validation"
# ============================================================================

class CompilerSynthesisRequest(BaseModel):
    target_subsystem: Literal["Doctor SOAP", "Nurse SBAR", "Patient Triage", "Admin Readiness"]
    input_data_payload: Dict[str, Any] = Field(
        ...,
        description="Raw continuous vitals, LOINC labs, tabular ML outputs, or narrative symptoms"
    )
    verified_reference_ids: Optional[List[str]] = Field(
        default=None,
        description="Optional list of verified guideline IDs (e.g. ['ICMR-STW-DEN-2024'])"
    )


@router.post(
    "/compiler/doctor-soap",
    response_model=StructuredDoctorSOAP,
    summary="Compiler: Doctor SOAP & Differential Brief with Zero Vagueness & Fail-Closed Validation",
)
async def compile_doctor_soap_endpoint(
    body: CompilerSynthesisRequest,
    current_user: CurrentUser = Depends(require_role(["DOCTOR", "NURSE", "ADMIN"])),
) -> StructuredDoctorSOAP:
    return await synthesize_clinical_contract(
        target_subsystem="Doctor SOAP",
        raw_payload=body.input_data_payload,
        schema_cls=StructuredDoctorSOAP,
        verified_db_ids=body.verified_reference_ids,
    )


@router.post(
    "/compiler/nurse-handover",
    response_model=StructuredNurseHandover,
    summary="Compiler: Nurse SBAR Handover with Discrete Risk Bands & Fail-Closed Validation",
)
async def compile_nurse_handover_endpoint(
    body: CompilerSynthesisRequest,
    current_user: CurrentUser = Depends(require_role(["DOCTOR", "NURSE", "ADMIN"])),
) -> StructuredNurseHandover:
    return await synthesize_clinical_contract(
        target_subsystem="Nurse SBAR",
        raw_payload=body.input_data_payload,
        schema_cls=StructuredNurseHandover,
        verified_db_ids=body.verified_reference_ids,
    )


@router.post(
    "/compiler/patient-triage",
    response_model=StructuredPatientTriage,
    summary="Compiler: Patient Triage with Zero Probabilities Guard, Zero Hedging & Fail-Closed Validation",
)
async def compile_patient_triage_endpoint(
    body: CompilerSynthesisRequest,
    current_user: CurrentUser = Depends(require_role(["DOCTOR", "NURSE", "ADMIN"])),
) -> StructuredPatientTriage:
    return await synthesize_clinical_contract(
        target_subsystem="Patient Triage",
        raw_payload=body.input_data_payload,
        schema_cls=StructuredPatientTriage,
        verified_db_ids=body.verified_reference_ids,
    )


@router.post(
    "/compiler/admin-readiness",
    response_model=StructuredAdminReadiness,
    summary="Compiler: Admin Readiness Brief with SQL-grounded Inventory & Fail-Closed Validation",
)
async def compile_admin_readiness_endpoint(
    body: CompilerSynthesisRequest,
    current_user: CurrentUser = Depends(require_role(["DOCTOR", "NURSE", "ADMIN"])),
) -> StructuredAdminReadiness:
    return await synthesize_clinical_contract(
        target_subsystem="Admin Readiness",
        raw_payload=body.input_data_payload,
        schema_cls=StructuredAdminReadiness,
        verified_db_ids=body.verified_reference_ids,
    )


class PublicChatRequest(BaseModel):
    message: str = Field(..., description="User query or symptom description in English/Hinglish")
    symptoms: List[str] = Field(default_factory=list)


class PublicChatResponse(BaseModel):
    urgency_level: str
    is_emergency: bool
    is_emergency_breaker_active: bool
    triggered_rules: List[str]
    extracted_symptoms: List[str]
    recommended_department: str
    summary_message: str
    clinical_guidance: str
    precautions: List[str]
    watch_signs: List[str]
    relevant_guidelines: List[Dict[str, Any]] = Field(default_factory=list)

    @field_validator("summary_message", "clinical_guidance")
    @classmethod
    def assert_zero_raw_percentages(cls, v: str) -> str:
        # Zero Probabilities Guard (CLIN-002)
        validate_no_prohibited_percentages(v, "public_chat_message")
        return v

    @field_validator("precautions", "watch_signs", mode="after")
    @classmethod
    def assert_zero_percentages_in_lists(cls, items: List[str]) -> List[str]:
        # Zero Probabilities Guard (CLIN-002)
        for item in items:
            validate_no_prohibited_percentages(item, "list_item")
        return items


@router.post(
    "/public/chat",
    response_model=PublicChatResponse,
    summary="Public Clinical Assistant & Triage Query (Zero Auth Required, Fail-Closed Red Flag Armed)",
)
async def public_clinical_chat(
    payload: PublicChatRequest,
    db: AsyncSession = Depends(get_db),
) -> PublicChatResponse:
    """
    Public query and triage assistant for the landing page.
    Enforces deterministic Red-Flag Triage & Emergency Circuit-Breaker,
    hybrid RAG knowledge grounding, and patient-safe zero probability leakage.
    """
    triage_in = TriageRedFlagsInput(
        patient_id=None,
        symptoms=payload.symptoms,
        raw_text=payload.message,
    )
    triage_res = evaluate_triage_red_flags(triage_in)

    extracted_codes = [
        rule.split(":", 1)[1]
        for rule in triage_res.triggered_rules
        if rule.startswith("RED_FLAG_SYMPTOM:")
    ]

    lower_msg = payload.message.lower()
    keyword_map = [
        ("bukhar", "high_fever"),
        ("fever", "high_fever"),
        ("tez bukhar", "high_fever"),
        ("pain behind eyes", "retro_orbital_pain"),
        ("eyes", "retro_orbital_pain"),
        ("body aches", "myalgia"),
        ("body ache", "myalgia"),
        ("badan dard", "myalgia"),
        ("myalgia", "myalgia"),
        ("headache", "headache"),
        ("sir dard", "headache"),
        ("sar dard", "headache"),
        ("joint", "joint_pain"),
        ("jodo me dard", "joint_pain"),
        ("rash", "skin_rash"),
        ("chakte", "skin_rash"),
        ("vomiting", "vomiting"),
        ("ultee", "vomiting"),
        ("cough", "cough"),
        ("khansi", "cough"),
        ("fatigue", "fatigue"),
        ("kamzori", "fatigue"),
        ("chest pain", "chest_pain"),
        ("seene me dard", "chest_pain"),
        ("trouble breathing", "dyspnea"),
        ("shortness of breath", "dyspnea"),
        ("saans", "dyspnea"),
    ]
    for kw, code in keyword_map:
        if kw in lower_msg and code not in extracted_codes:
            extracted_codes.append(code)

    is_emergency = triage_res.is_emergency_breaker_active

    # Retrieve RAG guidelines if db is available
    rag_docs: List[Dict[str, Any]] = []
    try:
        rag_res = await hybrid_rag_search(query=payload.message, top_k=2, db=db)
        rag_docs = [
            {
                "citation_code": c.citation_code,
                "title": c.title,
                "text": c.text[:200] + "..." if len(c.text) > 200 else c.text,
                "similarity_score": round(float(c.similarity_score), 3),
            }
            for c in rag_res.top_k_results
        ]
    except Exception:
        rag_docs = []

    if is_emergency:
        urgency = "EMERGENCY"
        recommended_dept = "Emergency / Casualty (Call 108)"
        summary_msg = (
            "🚨 CRITICAL RED-FLAG ALERT: Acute emergency cardiorespiratory or neurological signs detected. "
            "Routine consultations are suspended. Please report immediately to the nearest Emergency Casualty Bay or dial 108 / 112 for an ambulance."
        )
        clinical_guidance = (
            "Your inputs indicate immediate life-safety risk (e.g. chest pain, severe dyspnea, or altered sensorium). "
            "Do NOT delay hospital transit. Keep the patient in a comfortable seated or recovery position and maintain airway clearance."
        )
        precautions = [
            "Immediately contact emergency services (108 in India or local ambulance).",
            "Do not administer solid foods, fluids, or unprescribed oral sedatives.",
            "Keep patient calm, loosen tight clothing around neck and chest.",
        ]
        watch_signs = [
            "Loss of consciousness or unresponsiveness",
            "Bluish lips or fingertips (cyanosis)",
            "Crushing substernal pressure radiating to jaw, neck, or left arm",
            "Inability to speak in full sentences due to breathlessness",
        ]
    else:
        urgency = "ROUTINE"
        # Determine department based on symptoms or query
        if any(c in ["chest_pain", "palpitations"] for c in extracted_codes):
            recommended_dept = "Cardiology OPD"
        elif any(c in ["cough", "dyspnea"] for c in extracted_codes):
            recommended_dept = "Pulmonology OPD"
        elif any(c in ["vomiting", "abdominal_pain", "loose_motion"] for c in extracted_codes):
            recommended_dept = "Gastroenterology OPD"
        elif any(c in ["headache", "dizziness"] for c in extracted_codes):
            recommended_dept = "Neurology OPD"
        else:
            recommended_dept = "General Medicine OPD"

        summary_msg = (
            f"Clinical intake evaluated. Detected symptom indicators: {', '.join(extracted_codes) if extracted_codes else 'General clinical inquiry'}. "
            "No acute life-threatening emergency flags detected."
        )
        
        # Build intelligent contextual guidance
        if "news2" in lower_msg:
            clinical_guidance = (
                "The Royal College of Physicians (RCP) NEWS2 score aggregates 7 physiological parameters "
                "(Respiration Rate, SpO2, Systolic BP, Pulse, Consciousness/ACVPU, Temperature, and Supplemental O2). "
                "Scores 0-4 indicate Low Risk, 5-6 Medium Risk, and 7-20 Critical Emergency triggering urgent medical team escalation."
            )
        elif "prescription" in lower_msg or "safety gate" in lower_msg or "interaction" in lower_msg:
            clinical_guidance = (
                "Medisense deploys a deterministic 6-Stage Fail-Closed Prescription Safety Gate. "
                "Every prescription order is evaluated for Drug-Drug Interactions (DDIs), patient allergen profiles, "
                "age/organ contraindications, maximum dosing ceilings, and hepatic/renal impairment adjustments with complete fail-closed recall."
            )
        elif extracted_codes:
            clinical_guidance = (
                f"Based on reported presentation ({', '.join(extracted_codes)}), this profile is best evaluated by "
                f"{recommended_dept}. Rest, stay hydrated, monitor vital indicators, and seek physician review if symptoms persist beyond 48 hours."
            )
        else:
            clinical_guidance = (
                "Medisense AI-HMS connects patient symptom intake, 7-parameter RCP NEWS2 vitals telemetry, "
                "TreeSHAP diagnostic explainability, DenseNet-121 radiograph Grad-CAM, and IDSP epidemiological forecasting to PostgreSQL 18."
            )

        precautions = [
            "Maintain adequate oral hydration with clean boiled water or electrolyte fluids.",
            "Record body temperature and resting pulse twice daily.",
            "Avoid self-administering scheduled antibiotics or NSAIDs prior to clinical evaluation.",
        ]
        watch_signs = [
            "Persistent high fever > 103°F unresponsive to basic antipyretics",
            "Sudden severe shortness of breath or resting chest tightness",
            "Severe persistent vomiting or inability to retain fluids",
            "Emergence of petechial rash or bleeding tendencies",
        ]

    return PublicChatResponse(
        urgency_level=urgency,
        is_emergency=is_emergency,
        is_emergency_breaker_active=is_emergency,
        triggered_rules=triage_res.triggered_rules,
        extracted_symptoms=extracted_codes,
        recommended_department=recommended_dept,
        summary_message=summary_msg,
        clinical_guidance=clinical_guidance,
        precautions=precautions,
        watch_signs=watch_signs,
        relevant_guidelines=rag_docs,
    )


# ---------------------------------------------------------------------------
# DL-2: Multi-Modality Medical Imaging Studio (Chest X-Ray 18, Skin Cancer, Brain MRI)
# ---------------------------------------------------------------------------
@router.get(
    "/imaging/modalities",
    summary="List supported medical imaging modalities, covered cancers/pathologies, and readiness",
)
async def list_medical_imaging_modalities(
    current_user: CurrentUser = Depends(require_role(["DOCTOR", "NURSE"])),
) -> Dict[str, Any]:
    return {
        "modalities": multi_modality_imaging_engine.get_modalities_status(),
    }


@router.post(
    "/imaging/analyze",
    response_model=MultiModalityImagingResult,
    summary="Run multi-modality medical imaging screening (Chest X-Ray 18, Skin Cancer ISIC, Brain Tumor MRI)",
)
async def analyze_multi_modality_medical_image(
    modality: str = Form(..., description="Imaging modality: 'chest_xray', 'skin_cancer', or 'brain_mri'"),
    generate_heatmap: bool = Form(default=True, description="Generate real Grad-CAM / input-gradient saliency overlay"),
    image: UploadFile = File(..., description="Medical image file (PNG/JPEG, max 20 MB)"),
    current_user: CurrentUser = Depends(require_role(["DOCTOR", "NURSE"])),
) -> MultiModalityImagingResult:
    raw_bytes = await image.read(MAX_XRAY_FILE_BYTES + 1)
    if len(raw_bytes) > MAX_XRAY_FILE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="IMAGE_TOO_LARGE: Maximum allowed medical image size is 20 MB.",
        )
    return await analyze_medical_image_async(
        modality=modality.strip().lower(),
        image_bytes=raw_bytes,
        generate_heatmap=generate_heatmap,
    )


# ---------------------------------------------------------------------------
# Multimodal Clinical Fusion (Symptoms + Vitals + Labs + Imaging + RAG)
# ---------------------------------------------------------------------------
@router.post(
    "/fusion/assess",
    response_model=MultimodalFusionResponse,
    summary="Run Multimodal Clinical Fusion across Symptoms (209), Vitals (NEWS2), Liver Labs (ML-2A), Imaging (DL-2), and RAG",
)
async def assess_multimodal_clinical_fusion(
    payload: MultimodalFusionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(require_role(["DOCTOR", "NURSE"])),
) -> MultimodalFusionResponse:
    return await run_multimodal_clinical_fusion(req=payload, db=db)


# ---------------------------------------------------------------------------
# Voice STT: Server-Side Offline faster-whisper Clinical Dictation
# ---------------------------------------------------------------------------
@router.get(
    "/voice/status",
    summary="Check readiness of local offline faster-whisper clinical STT engine",
)
async def get_voice_stt_status(
    current_user: CurrentUser = Depends(require_role(["DOCTOR", "NURSE"])),
) -> Dict[str, Any]:
    return whisper_stt_engine.get_readiness_status()


@router.post(
    "/voice/transcribe",
    response_model=VoiceTranscriptionResult,
    summary="Transcribe clinical voice dictation offline using local faster-whisper-small (INT8)",
)
async def transcribe_voice_dictation(
    audio: UploadFile = File(..., description="Audio recording (WebM/WAV/MP3/M4A/OGG, max 25 MB)"),
    language: Optional[str] = Form(default="auto", description="Optional ISO language code ('en', 'hi', or 'auto')"),
    current_user: CurrentUser = Depends(require_role(["DOCTOR", "NURSE"])),
) -> VoiceTranscriptionResult:
    raw_bytes = await audio.read(MAX_AUDIO_BYTES + 1)
    if len(raw_bytes) > MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="AUDIO_TOO_LARGE: Maximum allowed audio file size is 25 MB.",
        )
    return await transcribe_clinical_audio_async(
        audio_bytes=raw_bytes,
        filename=audio.filename or "dictation.webm",
        language=language,
    )
