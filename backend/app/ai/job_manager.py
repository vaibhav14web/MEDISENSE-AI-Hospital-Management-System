"""
backend/app/ai/job_manager.py
Cross-platform, hardware-agnostic concurrency & background AI job registry.
- Dynamic PyTorch compute device detection: cuda -> mps -> cpu
- Dynamic CPU ThreadPoolExecutor sized to min(32, (os.cpu_count() or 4) + 4)
- Conditional gpu_inference_lock = asyncio.Semaphore(1) active only when CUDA is detected
- Non-blocking job registry with POST /api/v1/ai/jobs (202 Accepted) and GET /api/v1/ai/jobs/{job_id}
"""
from __future__ import annotations

import asyncio
import functools
import logging
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Awaitable, Callable, Dict, Literal, Optional, Set, TypeVar
from uuid import UUID, uuid4

import anyio
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth.dependencies import (
    check_clinician_patient_care_scope,
    get_current_user,
)
from backend.app.config import settings
from backend.app.db.models.ai import ClinicalSecurityAuditLog
from backend.app.db.session import async_session_factory, get_db

logger = logging.getLogger(__name__)

R = TypeVar("R")
JobStatus = Literal["pending", "in_progress", "completed", "failed"]


# ============================================================================
# 1. Hardware Auto-Detection & Concurrency Primitives
# ============================================================================

def detect_compute_device() -> Literal["cuda", "mps", "cpu"]:
    """
    Dynamically selects the optimal compute device for PyTorch inference:
    `cuda` -> `mps` -> `cpu`.
    """
    try:
        import torch

        if torch.cuda.is_available():
            return "cuda"
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
    except Exception as exc:
        logger.debug("[JOB-MGR] Compute device probe fell back to CPU: %s", type(exc).__name__)
    return "cpu"


CPU_WORKER_COUNT: int = min(32, (os.cpu_count() or 4) + 4)
cpu_executor: ThreadPoolExecutor = ThreadPoolExecutor(
    max_workers=CPU_WORKER_COUNT,
    thread_name_prefix="aihms-cpu-ml",
)
_cpu_limiter: Optional[anyio.CapacityLimiter] = None

# Process-wide GPU inference lock active ONLY when a local CUDA device is detected
_CUDA_DETECTED: bool = detect_compute_device() == "cuda"
gpu_inference_lock: Optional[asyncio.Semaphore] = (
    asyncio.Semaphore(1) if _CUDA_DETECTED else None
)


def get_gpu_inference_lock() -> Optional[asyncio.Semaphore]:
    """
    Returns the active asyncio.Semaphore(1) if a local CUDA GPU is present, else None.
    """
    global gpu_inference_lock
    if detect_compute_device() == "cuda":
        if gpu_inference_lock is None:
            gpu_inference_lock = asyncio.Semaphore(1)
        return gpu_inference_lock
    return None


async def run_in_cpu_pool(func: Callable[..., R], *args: Any, **kwargs: Any) -> R:
    """
    Executes a CPU-bound function (XGBoost, TreeSHAP, whisper INT8, image processing)
    using `anyio.to_thread.run_sync` bounded by `CPU_WORKER_COUNT` without blocking the event loop.
    """
    global _cpu_limiter
    if _cpu_limiter is None:
        _cpu_limiter = anyio.CapacityLimiter(CPU_WORKER_COUNT)
    bound_call = functools.partial(func, *args, **kwargs)
    return await anyio.to_thread.run_sync(bound_call, limiter=_cpu_limiter)


def shutdown_cpu_pool(wait: bool = True) -> None:
    """Gracefully shuts down the CPU thread pool on application exit."""
    try:
        cpu_executor.shutdown(wait=wait)
    except Exception as exc:
        logger.debug("CPU executor shutdown notice: %s", exc)


# ============================================================================
# 2. Job Schemas, Explicit Allowlist, Role Policy & Background Task Registry
# ============================================================================

_JOB_TYPE_ALIASES: Dict[str, str] = {
    "ml_symptom": "ml_symptom",
    "ml-1": "ml_symptom",
    "symptom_xgb": "ml_symptom",
    "ml_ilpd_liver": "ml_ilpd_liver",
    "ml-2a": "ml_ilpd_liver",
    "ilpd_liver": "ml_ilpd_liver",
    "dl_chest_xray": "dl_chest_xray",
    "dl-1": "dl_chest_xray",
    "chest_xray": "dl_chest_xray",
    "rag_search": "rag_search",
    "rag": "rag_search",
    "llm_triage": "llm_triage",
    "llm_nurse_handover": "llm_nurse_handover",
    "llm_soap": "llm_soap",
    "llm_prescription": "llm_prescription",
    "llm_admin_brief": "llm_admin_brief",
    "llm_copilot": "llm_copilot",
    "ping": "ping",
    "echo": "ping",
    "test": "ping",
    "test_job": "ping",
}

JOB_ROLE_POLICY: Dict[str, Set[str]] = {
    "ml_symptom": {"DOCTOR", "NURSE", "ADMIN"},
    "ml_ilpd_liver": {"DOCTOR", "NURSE", "ADMIN"},
    "dl_chest_xray": {"DOCTOR", "NURSE"},
    "rag_search": {"DOCTOR", "NURSE", "ADMIN"},
    "llm_soap": {"DOCTOR", "NURSE"},
    "llm_prescription": {"DOCTOR", "NURSE"},
    "llm_nurse_handover": {"DOCTOR", "NURSE"},
    "llm_admin_brief": {"ADMIN"},
    "llm_triage": {"PATIENT", "DOCTOR", "NURSE", "ADMIN"},
    "llm_copilot": {"PATIENT", "DOCTOR", "NURSE", "ADMIN"},
    "ping": {"DOCTOR", "NURSE", "ADMIN"},
}

_FORBIDDEN_PAYLOAD_PATH_KEYS: Set[str] = {
    "image_path",
    "file_path",
    "file_uri",
    "path",
    "overlay_output_path",
    "weights_path",
}


def resolve_canonical_job_type(job_type: str) -> str:
    if not isinstance(job_type, str) or not job_type.strip():
        raise ValueError("job_type must be a non-empty string.")
    cleaned = job_type.lower().strip()
    canonical = _JOB_TYPE_ALIASES.get(cleaned)
    if canonical is None:
        raise ValueError(
            f"Unsupported AI job_type: '{job_type}'. Permitted job types: {sorted(JOB_ROLE_POLICY.keys())}"
        )
    return canonical


def _validate_no_arbitrary_paths(payload: Dict[str, Any]) -> None:
    if not isinstance(payload, dict):
        raise ValueError("Job payload must be a JSON object.")
    forbidden_found = _FORBIDDEN_PAYLOAD_PATH_KEYS.intersection(payload.keys())
    if forbidden_found:
        raise ValueError(
            f"ARBITRARY_IMAGE_PATH_PROHIBITED: Client-supplied filesystem path keys {sorted(forbidden_found)} are strictly prohibited."
        )
    for k, v in payload.items():
        if isinstance(v, str) and ("\x00" in v or ".." in v):
            raise ValueError(f"INVALID_PAYLOAD_VALUE: Prohibited path traversal or null byte in field '{k}'.")


class AIJobChestXRayPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    image_id: UUID = Field(
        ...,
        description="Trusted UUID of an uploaded chest X-ray record in imaging.medical_images.",
    )
    save_overlay: bool = Field(default=True)


class AIJobCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_type: str = Field(
        ...,
        description=(
            "Type of AI task to run: 'ml_symptom', 'ml_ilpd_liver', 'dl_chest_xray', "
            "'rag_search', 'llm_triage', 'llm_nurse_handover', 'llm_soap', 'llm_prescription', "
            "'llm_admin_brief', 'llm_copilot'"
        ),
    )
    payload: Dict[str, Any] = Field(
        default_factory=dict,
        description="Task-specific input parameters",
    )

    @field_validator("job_type")
    @classmethod
    def validate_allowlisted_job_type(cls, v: str) -> str:
        resolve_canonical_job_type(v)
        return v.strip()

    @model_validator(mode="after")
    def validate_payload_security(self) -> "AIJobCreateRequest":
        _validate_no_arbitrary_paths(self.payload)
        return self


class AIJobEnqueueResponse(BaseModel):
    job_id: str
    job_type: str
    status: JobStatus
    created_at: str
    device: str
    cpu_workers: int


class AIJobStatusResponse(BaseModel):
    job_id: str
    job_type: str
    status: JobStatus
    created_at: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    payload: Optional[Dict[str, Any]] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    owner_user_id: Optional[str] = None


class AIJobManager:
    """
    Thread-safe / async-safe background job registry for 2–20s AI inference tasks.
    """

    def __init__(self) -> None:
        self._jobs: Dict[str, AIJobStatusResponse] = {}
        self._tasks: Dict[str, asyncio.Task[Any]] = {}

    def get_job(self, job_id: str) -> Optional[AIJobStatusResponse]:
        return self._jobs.get(job_id)

    def enqueue(
        self,
        job_type: str,
        payload: Dict[str, Any],
        custom_runner: Optional[Callable[[], Awaitable[Any]]] = None,
        owner_user_id: Optional[str] = None,
        actor_user: Optional[Any] = None,
        break_glass_reason: Optional[str] = None,
    ) -> AIJobStatusResponse:
        # Bounded retention: purge older terminal jobs if registry exceeds 1000
        if len(self._jobs) > 1000:
            terminal_keys = [k for k, v in self._jobs.items() if v.status in ("completed", "failed")]
            for k in terminal_keys[:200]:
                self._jobs.pop(k, None)

        job_id = str(uuid4())
        now_iso = datetime.now(timezone.utc).isoformat()
        record = AIJobStatusResponse(
            job_id=job_id,
            job_type=job_type,
            status="pending",
            created_at=now_iso,
            payload=payload,
            result=None,
            error=None,
            owner_user_id=owner_user_id,
        )
        self._jobs[job_id] = record

        task = asyncio.create_task(
            self._execute_job(
                job_id,
                job_type,
                payload,
                custom_runner=custom_runner,
                actor_user=actor_user,
                break_glass_reason=break_glass_reason,
            )
        )
        self._tasks[job_id] = task
        return record

    async def _execute_job(
        self,
        job_id: str,
        job_type: str,
        payload: Dict[str, Any],
        custom_runner: Optional[Callable[[], Awaitable[Any]]] = None,
        actor_user: Optional[Any] = None,
        break_glass_reason: Optional[str] = None,
    ) -> None:
        record = self._jobs[job_id]
        record.status = "in_progress"
        record.started_at = datetime.now(timezone.utc).isoformat()

        try:
            if custom_runner is not None:
                output = await custom_runner()
            else:
                output = await self._dispatch_builtin_job(
                    job_type,
                    payload,
                    actor_user=actor_user,
                    break_glass_reason=break_glass_reason,
                )

            if isinstance(output, BaseModel):
                output_data = output.model_dump()
            else:
                output_data = output

            record.result = output_data
            record.payload = output_data if isinstance(output_data, dict) else {"data": output_data}
            record.status = "completed"
        except Exception as exc:
            logger.exception("Background AI job %s (%s) failed", job_id, job_type)
            record.status = "failed"
            record.error = str(exc)
        finally:
            record.completed_at = datetime.now(timezone.utc).isoformat()
            self._tasks.pop(job_id, None)

    async def _dispatch_builtin_job(
        self,
        job_type: str,
        payload: Dict[str, Any],
        actor_user: Optional[Any] = None,
        break_glass_reason: Optional[str] = None,
    ) -> Any:
        """
        Routes standard AI job types to their respective ML, DL, RAG, or LLM modules.
        Enforces execution-time role authorization, path-injection prohibition, and DB care-scope checks
        so direct invocation cannot bypass submission-time authorization.
        """
        _validate_no_arbitrary_paths(payload)
        canonical_type = resolve_canonical_job_type(job_type)

        # Generic echo/ping job for testing queue lifecycle
        if canonical_type == "ping":
            await asyncio.sleep(float(payload.get("sleep_seconds", 0.01)))
            return {
                "echo": payload,
                "device": detect_compute_device(),
                "cpu_workers": CPU_WORKER_COUNT,
            }

        # Execution-time authorization check: never allow direct execution without authorized actor_user
        allowed_roles = JOB_ROLE_POLICY[canonical_type]
        actor_role = getattr(actor_user, "role", None) if actor_user is not None else None
        if actor_user is None or actor_role not in allowed_roles:
            raise PermissionError(
                f"UNAUTHORIZED_JOB_EXECUTION: Role '{actor_role}' is not authorized to execute job_type '{canonical_type}'. Required one of {sorted(allowed_roles)}."
            )

        if canonical_type == "ml_symptom":
            from backend.app.ai.ml_symptom_xgb import predict_symptom_disease_async

            symptoms = payload.get("symptoms", [])
            top_k = int(payload.get("top_k", 5))
            return await predict_symptom_disease_async(symptoms=symptoms, top_k=top_k)

        if canonical_type == "ml_ilpd_liver":
            from backend.app.ai.ml_ilpd_liver_xgb import predict_ilpd_liver_async

            return await predict_ilpd_liver_async(payload)

        if canonical_type == "dl_chest_xray":
            from backend.app.ai.dl_chest_xray import DL1ChestXRayOutput, analyze_chest_xray_async
            from backend.app.routers.ai import _is_link_or_junction, _resolve_confined_xray_path

            xray_req = AIJobChestXRayPayload.model_validate(payload)
            async with async_session_factory() as session:
                img_res = await session.execute(
                    text("SELECT id, patient_id, file_uri FROM imaging.medical_images WHERE id = :iid"),
                    {"iid": xray_req.image_id},
                )
                img_row = img_res.mappings().first()
                if not img_row:
                    raise PermissionError("IMAGE_NOT_FOUND: Requested image identifier does not exist.")

                in_scope, is_bg = await check_clinician_patient_care_scope(
                    patient_id=img_row["patient_id"],
                    current_user=actor_user,
                    db=session,
                    break_glass_reason=break_glass_reason,
                )
                if not in_scope:
                    raise PermissionError(
                        "CLINICIAN_CARE_SCOPE_VIOLATION: Clinician is not authorized to access this patient's imaging record."
                    )

                resolved_path = _resolve_confined_xray_path(img_row["file_uri"], xray_req.image_id)
                image_bytes = resolved_path.read_bytes()

                overlay_output_path: Optional[str] = None
                if xray_req.save_overlay:
                    uploads_root = Path(settings.IMAGE_UPLOADS_DIR).resolve()
                    gradcam_dir = uploads_root / "gradcam"
                    if _is_link_or_junction(gradcam_dir):
                        raise PermissionError("IMAGE_NOT_FOUND: Overlay directory symlink rejected.")
                    gradcam_dir.mkdir(parents=True, exist_ok=True)
                    overlay_candidate = gradcam_dir / f"{xray_req.image_id}.png"
                    if _is_link_or_junction(overlay_candidate):
                        raise PermissionError("IMAGE_NOT_FOUND: Overlay file symlink rejected.")
                    overlay_output_path = str(overlay_candidate)

                result = await analyze_chest_xray_async(
                    image_bytes=image_bytes,
                    save_overlay=xray_req.save_overlay,
                    overlay_output_path=overlay_output_path,
                    image_id=str(xray_req.image_id),
                )

                audit_entry = ClinicalSecurityAuditLog(
                    actor_user_id=actor_user.id,
                    actor_role=actor_role,
                    patient_id=img_row["patient_id"],
                    action_category="XRAY_INFERENCE",
                    resource_table="imaging.medical_images",
                    resource_id=xray_req.image_id,
                    justification=break_glass_reason.strip() if (is_bg and break_glass_reason) else "IN_CARE_SCOPE",
                    ip_address=None,
                )
                session.add(audit_entry)
                await session.commit()

            safe_overlay_url = f"/api/v1/ai/dl/gradcam-image/{xray_req.image_id}" if xray_req.save_overlay else None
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

        if canonical_type == "rag_search":
            from backend.app.ai.rag_hybrid import hybrid_rag_search

            query = str(payload.get("query", ""))
            top_k = int(payload.get("top_k", 5))
            return await hybrid_rag_search(query=query, top_k=top_k)

        if canonical_type in (
            "llm_triage",
            "llm_nurse_handover",
            "llm_soap",
            "llm_prescription",
            "llm_admin_brief",
            "llm_copilot",
        ):
            from backend.app.ai.llm_orchestrator import (
                AdminOutbreakReadinessOutput,
                ClinicalCopilotStructuredOutput,
                DoctorPrescriptionStructuredOutput,
                DoctorSoapStructuredOutput,
                NurseHandoverStructuredOutput,
                PatientTriageStructuredOutput,
                llm_orchestrator,
            )
            from backend.app.routers.ai import authorize_and_resolve_patient_id

            schema_map = {
                "llm_triage": PatientTriageStructuredOutput,
                "llm_nurse_handover": NurseHandoverStructuredOutput,
                "llm_soap": DoctorSoapStructuredOutput,
                "llm_prescription": DoctorPrescriptionStructuredOutput,
                "llm_admin_brief": AdminOutbreakReadinessOutput,
                "llm_copilot": ClinicalCopilotStructuredOutput,
            }
            raw_pid = payload.get("patient_id")
            body_pid = UUID(str(raw_pid)) if raw_pid else None
            verified_pid: Optional[UUID] = None
            if canonical_type != "llm_admin_brief":
                async with async_session_factory() as session:
                    verified_pid = await authorize_and_resolve_patient_id(
                        body_patient_id=body_pid,
                        current_user=actor_user,
                        db=session,
                        purpose=str(payload.get("purpose") or "CLINICAL_DECISION_SUPPORT"),
                        requested_provider=payload.get("requested_provider"),
                    )

            prompt = str(payload.get("prompt") or payload.get("message") or "Clinical summary request")
            rag_candidates = payload.get("rag_candidates")
            patient_pii = payload.get("patient_pii")
            return await llm_orchestrator.generate_structured(
                prompt=prompt,
                response_schema=schema_map[canonical_type],
                rag_candidates=rag_candidates,
                patient_pii=patient_pii,
                patient_id=verified_pid,
                requested_provider=payload.get("requested_provider"),
                actor_user_id=getattr(actor_user, "id", None),
                actor_role=actor_role,
            )

        raise ValueError(f"Unsupported AI job_type: '{job_type}'")


job_manager = AIJobManager()


# ============================================================================
# 3. FastAPI Endpoints: POST /api/v1/ai/jobs & GET /api/v1/ai/jobs/{job_id}
# ============================================================================

router = APIRouter(prefix="/api/v1/ai", tags=["AI Jobs & Concurrency"])


@router.post(
    "/jobs",
    response_model=AIJobEnqueueResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Enqueue a non-blocking background AI job (returns 202 Accepted)",
)
async def enqueue_ai_job(
    request: AIJobCreateRequest,
    http_request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Any = Depends(get_current_user),
) -> AIJobEnqueueResponse:
    canonical_type = resolve_canonical_job_type(request.job_type)
    allowed_roles = JOB_ROLE_POLICY[canonical_type]
    user_role = getattr(current_user, "role", None)

    # 1. Enforce strict role authorization per job_type
    if user_role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"INSUFFICIENT_PERMISSIONS: Role '{user_role}' is not authorized to submit job_type '{canonical_type}'. Required one of {sorted(allowed_roles)}.",
        )

    # 2. Enforce strict payload validation and resource ownership / care-scope checks at submission time
    if canonical_type == "dl_chest_xray":
        try:
            xray_payload = AIJobChestXRayPayload.model_validate(request.payload)
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=exc.errors(),
            ) from exc

        from backend.app.routers.ai import _authorize_and_load_xray_record, _resolve_confined_xray_path

        img_row, _ = await _authorize_and_load_xray_record(
            image_id=xray_payload.image_id,
            request=http_request,
            db=db,
            current_user=current_user,
        )
        _resolve_confined_xray_path(img_row["file_uri"], xray_payload.image_id)

    elif canonical_type in ("llm_triage", "llm_nurse_handover", "llm_soap", "llm_prescription", "llm_copilot"):
        from backend.app.routers.ai import authorize_and_resolve_patient_id

        raw_pid = request.payload.get("patient_id")
        body_pid: Optional[UUID] = None
        if raw_pid is not None:
            try:
                body_pid = UUID(str(raw_pid))
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="INVALID_PATIENT_ID: patient_id in payload must be a valid UUID.",
                ) from exc

        await authorize_and_resolve_patient_id(
            body_patient_id=body_pid,
            current_user=current_user,
            db=db,
            purpose=str(request.payload.get("purpose") or "CLINICAL_DECISION_SUPPORT"),
            requested_provider=request.payload.get("requested_provider"),
        )

    elif canonical_type == "ml_symptom":
        top_k = request.payload.get("top_k", 5)
        if not isinstance(top_k, int) or top_k < 1 or top_k > 41:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="INVALID_TOP_K: top_k must be an integer between 1 and 41.",
            )
        symptoms = request.payload.get("symptoms", [])
        if not isinstance(symptoms, list):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="INVALID_SYMPTOMS: symptoms must be a list of symptom strings.",
            )

    owner_id = str(current_user.id) if current_user and hasattr(current_user, "id") and current_user.id else None
    header_bg = http_request.headers.get("X-Break-Glass-Reason")
    record = job_manager.enqueue(
        job_type=request.job_type,
        payload=request.payload,
        owner_user_id=owner_id,
        actor_user=current_user,
        break_glass_reason=header_bg,
    )
    return AIJobEnqueueResponse(
        job_id=record.job_id,
        job_type=record.job_type,
        status=record.status,
        created_at=record.created_at,
        device=detect_compute_device(),
        cpu_workers=CPU_WORKER_COUNT,
    )


@router.get(
    "/jobs/{job_id}",
    response_model=AIJobStatusResponse,
    summary="Poll background AI job status (pending / in_progress / completed / failed + payload)",
)
async def get_ai_job_status(
    job_id: str,
    current_user: Any = Depends(get_current_user),
) -> AIJobStatusResponse:
    record = job_manager.get_job(job_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "AI_JOB_NOT_FOUND", "message": f"Job '{job_id}' not found."},
        )
    user_role = getattr(current_user, "role", None)
    user_id = str(getattr(current_user, "id", None)) if getattr(current_user, "id", None) else None
    if user_role != "ADMIN" and record.owner_user_id is not None:
        if user_id != str(record.owner_user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "AI_JOB_FORBIDDEN", "message": "Access to another user's AI job is denied."},
            )
    return record

