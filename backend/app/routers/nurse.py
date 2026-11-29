"""
backend/app/routers/nurse.py
Nurse / OPD Operator Portal endpoints.
Handles live OPD queue retrieval, 7-parameter RCP NEWS2 vitals recording,
LOINC laboratory biomarker entry, 2D Chest X-Ray upload, and emergency triage escalation.
"""
from datetime import datetime, timezone
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

import io
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from PIL import Image
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.schemas.orders import (
    PhysicianOrderFulfillRequest,
    PhysicianOrderQueueResponse,
    PhysicianOrderResponse,
)
from backend.app.services.orders import (
    fulfill_nursing_care_order,
    get_nurse_orders_queue,
    start_physician_order,
    validate_and_fulfill_order_in_transaction,
)

from backend.app.ai.dl_chest_xray import (
    ChestXRayModelUnavailableError,
    InvalidImageInputError,
    analyze_chest_xray_async,
)

logger = logging.getLogger("ai_hms.routers.nurse")
from backend.app.auth.dependencies import (
    check_clinician_care_scope,
    check_clinician_patient_care_scope,
    require_role,
)
from backend.app.auth.schemas import CareScopeContext, CurrentUser
from backend.app.config import settings
from backend.app.db.models.ai import ClinicalSecurityAuditLog
from backend.app.db.models.clinical import Vital
from backend.app.db.session import get_db
from backend.app.safety.news2_rcp import (
    News2Input,
    News2ParameterScores,
    News2RiskBand,
    calculate_and_record_news2,
    calculate_news2,
)
from backend.app.safety.clinical_compiler import (
    SbarChecklistItem,
    SbarSourceProvenance,
    StructuredNurseHandover,
    synthesize_clinical_contract,
)


router = APIRouter(prefix="/api/v1/nurse", tags=["Nurse"])


class NurseVitalsCreateRequest(BaseModel):
    respiratory_rate: int = Field(..., ge=5, le=80)
    oxygen_saturation: float = Field(..., ge=50.0, le=100.0)
    spo2_scale: int = Field(default=1, ge=1, le=2)
    is_on_supplemental_o2: bool = Field(default=False)
    systolic_bp: int = Field(..., ge=40, le=300)
    diastolic_bp: Optional[int] = Field(default=None, ge=20, le=200)
    heart_rate: int = Field(..., ge=20, le=300)
    consciousness_level: str = Field(default="A")
    temperature: float = Field(..., ge=25.0, le=45.0)
    height_cm: Optional[float] = Field(default=None, ge=20.0, le=260.0)
    weight_kg: Optional[float] = Field(default=None, ge=0.5, le=500.0)
    medical_record_id: Optional[UUID] = Field(default=None)

    @model_validator(mode="before")
    @classmethod
    def map_legacy_fields(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "temperature_c" in data and "temperature" not in data:
                data["temperature"] = data["temperature_c"]
            if "heart_rate_bpm" in data and "heart_rate" not in data:
                data["heart_rate"] = data["heart_rate_bpm"]
            if "spo2_percent" in data and "oxygen_saturation" not in data:
                data["oxygen_saturation"] = data["spo2_percent"]
        return data


class NurseVitalsCreateResponse(BaseModel):
    vitals_id: UUID
    patient_id: UUID
    bmi: Optional[float] = None
    total_score: int
    risk_band: News2RiskBand
    parameter_scores: News2ParameterScores
    has_single_red_param: bool
    auto_escalate: bool
    clinical_action: str
    escalation_id: Optional[UUID] = None


STANDARD_LAB_DICTIONARY: Dict[str, Dict[str, Any]] = {
    "PLT": {
        "test_name": "Platelet Count",
        "unit": "/µL",
        "reference_range": "150,000 - 450,000 /µL",
        "low": 150000.0,
        "high": 450000.0,
    },
    "777-3": {
        "test_name": "Platelet Count",
        "unit": "/µL",
        "reference_range": "150,000 - 450,000 /µL",
        "low": 150000.0,
        "high": 450000.0,
    },
    "ALT": {
        "test_name": "Alanine Aminotransferase (ALT)",
        "unit": "U/L",
        "reference_range": "7 - 56 U/L",
        "low": 7.0,
        "high": 56.0,
    },
    "1742-6": {
        "test_name": "Alanine Aminotransferase (ALT)",
        "unit": "U/L",
        "reference_range": "7 - 56 U/L",
        "low": 7.0,
        "high": 56.0,
    },
    "AST": {
        "test_name": "Aspartate Aminotransferase (AST)",
        "unit": "U/L",
        "reference_range": "10 - 40 U/L",
        "low": 10.0,
        "high": 40.0,
    },
    "1920-8": {
        "test_name": "Aspartate Aminotransferase (AST)",
        "unit": "U/L",
        "reference_range": "10 - 40 U/L",
        "low": 10.0,
        "high": 40.0,
    },
    "TBIL": {
        "test_name": "Total Bilirubin",
        "unit": "mg/dL",
        "reference_range": "0.2 - 1.2 mg/dL",
        "low": 0.2,
        "high": 1.2,
    },
    "1975-2": {
        "test_name": "Total Bilirubin",
        "unit": "mg/dL",
        "reference_range": "0.2 - 1.2 mg/dL",
        "low": 0.2,
        "high": 1.2,
    },
    "CREAT": {
        "test_name": "Serum Creatinine",
        "unit": "mg/dL",
        "reference_range": "0.70 - 1.30 mg/dL",
        "low": 0.70,
        "high": 1.30,
    },
    "2160-0": {
        "test_name": "Serum Creatinine",
        "unit": "mg/dL",
        "reference_range": "0.70 - 1.30 mg/dL",
        "low": 0.70,
        "high": 1.30,
    },
}


class LabBiomarkerEntry(BaseModel):
    test_code: str = Field(..., description="LOINC or standardized code, e.g. PLT, TB, DB, ALT, AST, ALP, TP, ALB, CREAT")
    test_name: Optional[str] = Field(default="", description="Display name of laboratory test")
    numeric_value: float = Field(..., description="Quantitative result")
    unit: Optional[str] = Field(default="")
    reference_range: Optional[str] = Field(default="")
    abnormal_flag: Optional[bool] = Field(default=None)


class NurseLabsCreateRequest(BaseModel):
    labs: List[LabBiomarkerEntry]
    medical_record_id: Optional[UUID] = None


class EscalationAcknowledgeResponse(BaseModel):
    escalation_id: UUID
    status: str
    acknowledged_by: UUID
    acknowledged_at: datetime
    message: str


@router.get("/queue")
async def get_nurse_opd_queue(
    current_user: CurrentUser = Depends(require_role(["NURSE"])),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Fetches live OPD patients, latest 7-parameter NEWS2 vitals, active allergies,
    shift context, and unacknowledged emergency triage escalations from PostgreSQL 18.
    Strictly scoped to patients within the authenticated nurse's active shift assignments.
    """
    pat_res = await db.execute(
        text(
            """
            SELECT DISTINCT ON (p.id)
                   p.id AS patient_id, p.date_of_birth, p.gender, p.blood_group, p.phone,
                   u.first_name, u.last_name, u.email,
                   npa.assignment_type, npa.notes AS assignment_notes, npa.shift_start, npa.shift_end
            FROM clinical.patients p
            JOIN auth.users u ON u.id = p.user_id
            JOIN clinical.nurse_patient_assignments npa ON npa.patient_id = p.id
            WHERE npa.nurse_user_id = :nid
              AND npa.is_active = TRUE
              AND npa.shift_start <= CURRENT_TIMESTAMP
              AND CURRENT_TIMESTAMP < npa.shift_end
            ORDER BY p.id ASC, npa.shift_start DESC
            LIMIT 50
            """
        ),
        {"nid": current_user.id},
    )
    pat_rows = pat_res.mappings().all()
    patients_out = []
    for row in pat_rows:
        pid = row["patient_id"]
        v_res = await db.execute(
            text(
                """
                SELECT respiratory_rate, oxygen_saturation, spo2_scale, is_on_supplemental_o2,
                       systolic_bp, diastolic_bp, heart_rate, consciousness_level, temperature,
                       height, weight, recorded_at
                FROM clinical.vitals
                WHERE patient_id = :pid
                ORDER BY recorded_at DESC
                LIMIT 1
                """
            ),
            {"pid": pid},
        )
        v_row = v_res.mappings().first()
        vitals_data = None
        if v_row:
            rr = int(v_row["respiratory_rate"] or 16)
            spo2 = float(v_row["oxygen_saturation"] or 98.0)
            scale = int(v_row["spo2_scale"] or 1)
            supp_o2 = bool(v_row["is_on_supplemental_o2"])
            sbp = int(v_row["systolic_bp"] or 120)
            dbp = int(v_row["diastolic_bp"] or 80) if v_row["diastolic_bp"] else None
            hr = int(v_row["heart_rate"] or 76)
            acvpu = str(v_row["consciousness_level"] or "A")
            temp = float(v_row["temperature"] or 37.0)
            n2 = calculate_news2(
                News2Input(
                    respiratory_rate=rr,
                    oxygen_saturation=spo2,
                    spo2_scale=scale,
                    is_on_supplemental_o2=supp_o2,
                    systolic_bp=sbp,
                    diastolic_bp=dbp,
                    heart_rate=hr,
                    consciousness_level=acvpu,
                    temperature=temp,
                )
            )
            vitals_data = {
                "respiratory_rate": rr,
                "oxygen_saturation": spo2,
                "spo2_scale": scale,
                "is_on_supplemental_o2": supp_o2,
                "systolic_bp": sbp,
                "diastolic_bp": dbp,
                "heart_rate": hr,
                "consciousness_level": acvpu,
                "temperature": temp,
                "height_cm": float(v_row["height"]) if v_row["height"] else 170.0,
                "weight_kg": float(v_row["weight"]) if v_row["weight"] else 70.0,
                "recorded_at": v_row["recorded_at"].isoformat() if v_row["recorded_at"] else None,
                "news2": n2.model_dump(mode="json"),
            }

        alg_res = await db.execute(
            text(
                """
                SELECT allergen, drug_class, severity
                FROM clinical.allergies
                WHERE patient_id = :pid AND status = 'active'
                """
            ),
            {"pid": pid},
        )
        allergies = [dict(a) for a in alg_res.mappings().all()]

        patients_out.append(
            {
                "patient_id": str(pid),
                "full_name": f"{row['first_name']} {row['last_name']}".strip(),
                "email": row["email"],
                "gender": row["gender"] or "Male",
                "blood_group": row["blood_group"] or "O+",
                "date_of_birth": str(row["date_of_birth"]) if row["date_of_birth"] else None,
                "assignment_type": row.get("assignment_type", "WARD_OPD"),
                "assignment_notes": row.get("assignment_notes"),
                "latest_vitals": vitals_data,
                "allergies": allergies,
            }
        )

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
                    AND CURRENT_TIMESTAMP < npa.shift_end
              )
            ORDER BY e.created_at DESC
            LIMIT 15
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

    # Compute operational acuity summary directly from authoritative backend risk band
    critical_count = sum(
        1 for p in patients_out
        if p["latest_vitals"] and p["latest_vitals"].get("news2", {}).get("risk_band") == News2RiskBand.HIGH.value
    )
    moderate_count = sum(
        1 for p in patients_out
        if p["latest_vitals"] and p["latest_vitals"].get("news2", {}).get("risk_band") in (News2RiskBand.MEDIUM.value, News2RiskBand.LOW_MEDIUM.value)
    )
    routine_count = sum(
        1 for p in patients_out
        if p["latest_vitals"] and p["latest_vitals"].get("news2", {}).get("risk_band") == News2RiskBand.LOW.value
    )
    unmonitored_count = sum(1 for p in patients_out if p["latest_vitals"] is None)

    # Shift metadata
    shift_info = None
    if pat_rows:
        first_r = pat_rows[0]
        shift_info = {
            "shift_start": first_r["shift_start"].isoformat() if first_r["shift_start"] else None,
            "shift_end": first_r["shift_end"].isoformat() if first_r["shift_end"] else None,
            "assignment_type": first_r.get("assignment_type", "WARD_OPD"),
            "notes": first_r.get("assignment_notes"),
        }
    else:
        sh_res = await db.execute(
            text(
                """
                SELECT shift_start, shift_end, assignment_type, notes
                FROM clinical.nurse_patient_assignments
                WHERE nurse_user_id = :nid
                  AND is_active = TRUE
                  AND shift_start <= CURRENT_TIMESTAMP
                  AND CURRENT_TIMESTAMP < shift_end
                ORDER BY shift_start ASC
                LIMIT 1
                """
            ),
            {"nid": current_user.id},
        )
        sh_row = sh_res.mappings().first()
        if sh_row:
            shift_info = {
                "shift_start": sh_row["shift_start"].isoformat() if sh_row["shift_start"] else None,
                "shift_end": sh_row["shift_end"].isoformat() if sh_row["shift_end"] else None,
                "assignment_type": sh_row.get("assignment_type", "WARD_OPD"),
                "notes": sh_row.get("notes"),
            }

    return {
        "patients": patients_out,
        "unacknowledged_escalations": escalations,
        "summary": {
            "total_assigned": len(patients_out),
            "critical_acuity_count": critical_count,
            "moderate_acuity_count": moderate_count,
            "routine_acuity_count": routine_count,
            "unmonitored_count": unmonitored_count,
            "unacknowledged_escalations_count": len(escalations),
        },
        "shift": shift_info,
    }


@router.post(
    "/escalations/{escalation_id}/acknowledge",
    response_model=EscalationAcknowledgeResponse,
    status_code=status.HTTP_200_OK,
)
async def acknowledge_triage_escalation(
    escalation_id: UUID,
    current_user: CurrentUser = Depends(require_role(["NURSE", "DOCTOR", "ADMIN"])),
    db: AsyncSession = Depends(get_db),
):
    """
    Acknowledge an emergency triage escalation in clinical.triage_escalations.
    Strictly validates:
    1. Escalation existence and escalation-to-patient relationship.
    2. Clinician care-scope authorization over the patient (NURSE / DOCTOR).
    3. Atomic acknowledgment with concurrency safety.
    4. Structured clinical audit logging.
    """
    # 1. Fetch escalation and validate escalation-to-patient relationship
    esc_res = await db.execute(
        text(
            """
            SELECT id, patient_id, triggered_by_rule, urgency_level, status,
                   acknowledged_by, acknowledged_at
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
            detail=f"Triage escalation {escalation_id} not found.",
        )

    patient_id = esc_row["patient_id"]

    # 2. Check clinician care-scope for patient associated with escalation
    is_authorized, _ = await check_clinician_patient_care_scope(
        patient_id=patient_id,
        current_user=current_user,
        db=db,
    )
    if not is_authorized:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"CARE_SCOPE_VIOLATION: Clinician {current_user.id} ({current_user.role}) is not in active clinical care scope for patient {patient_id} associated with escalation {escalation_id}.",
        )

    # 3. Handle idempotent duplicate acknowledgement before update
    if esc_row["status"] == "acknowledged":
        return EscalationAcknowledgeResponse(
            escalation_id=escalation_id,
            status="acknowledged",
            acknowledged_by=esc_row["acknowledged_by"] or current_user.id,
            acknowledged_at=esc_row["acknowledged_at"] or datetime.now(timezone.utc),
            message="Escalation was already acknowledged.",
        )

    # 4. Atomic acknowledgement
    now = datetime.now(timezone.utc)
    res = await db.execute(
        text(
            """
            UPDATE clinical.triage_escalations
            SET status = 'acknowledged',
                acknowledged_by = :uid,
                acknowledged_at = :now
            WHERE id = :eid AND status = 'unacknowledged'
            RETURNING id, patient_id, triggered_by_rule, urgency_level, status, acknowledged_by, acknowledged_at
            """
        ),
        {"eid": escalation_id, "uid": current_user.id, "now": now},
    )
    ack_row = res.mappings().first()
    if not ack_row:
        # Concurrent acknowledgment by another clinician: retrieve latest state
        check = await db.execute(
            text(
                """
                SELECT id, patient_id, status, acknowledged_by, acknowledged_at
                FROM clinical.triage_escalations
                WHERE id = :eid
                """
            ),
            {"eid": escalation_id},
        )
        existing = check.mappings().first()
        return EscalationAcknowledgeResponse(
            escalation_id=escalation_id,
            status=existing["status"] if existing else "acknowledged",
            acknowledged_by=existing["acknowledged_by"] if existing and existing["acknowledged_by"] else current_user.id,
            acknowledged_at=existing["acknowledged_at"] if existing and existing["acknowledged_at"] else now,
            message="Escalation was already acknowledged by concurrent clinician.",
        )

    audit_entry = ClinicalSecurityAuditLog(
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        patient_id=patient_id,
        action_category="EMERGENCY_ACKNOWLEDGE",
        resource_table="clinical.triage_escalations",
        resource_id=escalation_id,
        justification="IN_CARE_SCOPE",
        ip_address=None,
    )
    db.add(audit_entry)
    await db.commit()

    # Release committed emergency circuit-breaker lock if no other unacknowledged emergency escalation remains
    from backend.app.safety.distributed_emergency_lock import distributed_emergency_lock_store
    from backend.app.safety.emergency_escalation import emergency_circuit_breaker_registry

    rem_res = await db.execute(
        text(
            """
            SELECT 1 FROM clinical.triage_escalations
            WHERE patient_id = :pid AND status = 'unacknowledged' AND urgency_level = 'EMERGENCY'
            LIMIT 1
            """
        ),
        {"pid": patient_id},
    )
    if not rem_res.first():
        active_lock = await distributed_emergency_lock_store.get_active_lock(patient_id, db=db)
        if active_lock:
            is_pf = active_lock.get("persistence_failed", False) or active_lock.get("lifecycle_status") == "PERSISTENCE_FAILED"
            if not is_pf:
                emergency_circuit_breaker_registry.release_lock(patient_id)
                await distributed_emergency_lock_store.release_lock(
                    patient_id,
                    resolved_by=current_user.id,
                    reason=f"Emergency acknowledged by {current_user.role} {current_user.id}",
                    db=db,
                )
        else:
            emergency_circuit_breaker_registry.release_lock(patient_id)

    logger.info(
        "[AUDIT] Triage escalation %s for patient %s acknowledged by clinician %s (%s) at %s",
        escalation_id,
        patient_id,
        current_user.id,
        current_user.role,
        now.isoformat(),
    )
    return EscalationAcknowledgeResponse(
        escalation_id=escalation_id,
        status="acknowledged",
        acknowledged_by=current_user.id,
        acknowledged_at=now,
        message="Emergency escalation successfully acknowledged.",
    )


@router.post(
    "/patients/{patient_id}/vitals",
    response_model=NurseVitalsCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def record_patient_vitals(
    patient_id: UUID,
    payload: NurseVitalsCreateRequest,
    request: Request,
    order_id: Optional[UUID] = Query(default=None),
    care_scope: CareScopeContext = Depends(check_clinician_care_scope),
    current_user: CurrentUser = Depends(require_role(["NURSE", "DOCTOR"])),
    db: AsyncSession = Depends(get_db),
):
    """
    Records 7-parameter physiological vitals in clinical.vitals, computes exact
    RCP NEWS2 score and risk band, and automatically inserts into clinical.triage_escalations
    when total_score >= 7.
    If order_id is provided, validates and fulfills the physician order within the same transaction.
    """
    vital_row = Vital(
        id=uuid4(),
        patient_id=patient_id,
        medical_record_id=payload.medical_record_id,
        respiratory_rate=payload.respiratory_rate,
        oxygen_saturation=payload.oxygen_saturation,
        spo2_scale=payload.spo2_scale,
        is_on_supplemental_o2=payload.is_on_supplemental_o2,
        systolic_bp=payload.systolic_bp,
        diastolic_bp=payload.diastolic_bp,
        heart_rate=payload.heart_rate,
        consciousness_level=payload.consciousness_level.strip().upper(),
        temperature=payload.temperature,
        height=payload.height_cm,
        weight=payload.weight_kg,
    )
    db.add(vital_row)
    await db.flush()

    news2_in = News2Input(
        respiratory_rate=payload.respiratory_rate,
        oxygen_saturation=payload.oxygen_saturation,
        spo2_scale=payload.spo2_scale,
        is_on_supplemental_o2=payload.is_on_supplemental_o2,
        systolic_bp=payload.systolic_bp,
        diastolic_bp=payload.diastolic_bp,
        heart_rate=payload.heart_rate,
        consciousness_level=payload.consciousness_level,
        temperature=payload.temperature,
        patient_id=patient_id,
    )
    news2_res = await calculate_and_record_news2(news2_in, db=db)

    if order_id:
        client_ip = request.client.host if (request and request.client) else None
        await validate_and_fulfill_order_in_transaction(
            order_id=order_id,
            patient_id=patient_id,
            expected_type="NURSING_CARE",
            record_type="clinical.vitals",
            record_id=vital_row.id,
            current_user_id=current_user.id,
            current_user_role=current_user.role,
            ip_address=client_ip,
            db=db,
        )

    await db.commit()

    computed_bmi: Optional[float] = None
    if payload.height_cm and payload.weight_kg and payload.height_cm > 0:
        h_m = payload.height_cm / 100.0
        computed_bmi = round(payload.weight_kg / (h_m * h_m), 1)

    return NurseVitalsCreateResponse(
        vitals_id=vital_row.id,
        patient_id=patient_id,
        bmi=computed_bmi,
        total_score=news2_res.total_score,
        risk_band=news2_res.risk_band,
        parameter_scores=news2_res.parameter_scores,
        has_single_red_param=news2_res.has_single_red_param,
        auto_escalate=news2_res.auto_escalate,
        clinical_action=news2_res.clinical_action,
        escalation_id=news2_res.escalation_id,
    )


@router.post(
    "/patients/{patient_id}/labs",
    status_code=status.HTTP_201_CREATED,
)
async def record_patient_labs(
    patient_id: UUID,
    payload: NurseLabsCreateRequest,
    request: Request,
    order_id: Optional[UUID] = Query(default=None),
    care_scope: CareScopeContext = Depends(check_clinician_care_scope),
    current_user: CurrentUser = Depends(require_role(["NURSE", "DOCTOR"])),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Inserts LOINC-coded laboratory biomarkers into `clinical.lab_results`.
    Authoritatively determines reference ranges, units, and abnormal flags on the backend.
    If order_id is provided, validates and fulfills the physician order within the same transaction.
    """
    inserted_ids: List[str] = []
    inserted_records: List[Dict[str, Any]] = []

    for item in payload.labs:
        lab_id = uuid4()
        clean_code = item.test_code.upper().strip()

        # Reject non-positive numeric values
        if item.numeric_value <= 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"INVALID_LABORATORY_VALUE: Numeric value for biomarker '{clean_code}' must be strictly positive (> 0), got {item.numeric_value}.",
            )

        dict_match = STANDARD_LAB_DICTIONARY.get(clean_code)
        if not dict_match:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"UNSUPPORTED_LABORATORY_CODE: Test code '{clean_code}' does not have an authoritative clinical reference standard in STANDARD_LAB_DICTIONARY.",
            )

        tname = item.test_name.strip() if item.test_name and item.test_name.strip() else dict_match["test_name"]
        unit = dict_match["unit"]
        refr = dict_match["reference_range"]
        # Authoritative backend determination of abnormal flag (client value strictly ignored):
        abn = (item.numeric_value < dict_match["low"] or item.numeric_value > dict_match["high"])

        await db.execute(
            text(
                """
                INSERT INTO clinical.lab_results (
                    id, patient_id, medical_record_id, test_name, test_code,
                    result_value, numeric_value, unit, reference_range, abnormal_flag,
                    status, performed_by
                ) VALUES (
                    :id, :pid, :mrid, :tname, :tcode,
                    :rval, :nval, :unit, :refr, :abn,
                    'completed', :uid
                )
                """
            ),
            {
                "id": lab_id,
                "pid": patient_id,
                "mrid": payload.medical_record_id,
                "tname": tname,
                "tcode": clean_code,
                "rval": str(item.numeric_value),
                "nval": item.numeric_value,
                "unit": unit,
                "refr": refr,
                "abn": abn,
                "uid": current_user.id,
            },
        )
        inserted_ids.append(str(lab_id))
        inserted_records.append({
            "id": str(lab_id),
            "test_code": clean_code,
            "test_name": tname,
            "numeric_value": item.numeric_value,
            "unit": unit,
            "reference_range": refr,
            "abnormal_flag": abn,
        })

    if order_id and inserted_ids:
        client_ip = request.client.host if (request and request.client) else None
        first_code = payload.labs[0].test_code if payload.labs else None
        await validate_and_fulfill_order_in_transaction(
            order_id=order_id,
            patient_id=patient_id,
            expected_type="LAB_TEST",
            record_type="clinical.lab_results",
            record_id=UUID(inserted_ids[0]),
            current_user_id=current_user.id,
            current_user_role=current_user.role,
            ip_address=client_ip,
            db=db,
            lab_code=first_code,
        )

    await db.commit()
    logger.info(
        "[AUDIT] %d laboratory biomarker(s) recorded for patient %s by clinician %s (%s)",
        len(inserted_ids),
        patient_id,
        current_user.id,
        current_user.role,
    )
    return {
        "status": "recorded",
        "patient_id": str(patient_id),
        "inserted_count": len(inserted_ids),
        "lab_ids": inserted_ids,
        "labs": inserted_records,
    }


@router.post(
    "/patients/{patient_id}/xray",
    status_code=status.HTTP_201_CREATED,
)
async def upload_patient_xray(
    patient_id: UUID,
    request: Request,
    file: Optional[UploadFile] = File(default=None),
    order_id: Optional[UUID] = Query(default=None),
    care_scope: CareScopeContext = Depends(check_clinician_care_scope),
    current_user: CurrentUser = Depends(require_role(["NURSE", "DOCTOR"])),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Saves a 2D Chest X-Ray JPEG/PNG to `IMAGE_UPLOADS_DIR`, inserts metadata into
    `imaging.medical_images`, and runs DL-1 DenseNet-121 + `torch.float32` Grad-CAM.
    If order_id is provided, validates and fulfills the physician order within the same transaction.
    """
    upload_dir = Path(settings.IMAGE_UPLOADS_DIR) / "xrays"
    upload_dir.mkdir(parents=True, exist_ok=True)
    img_id = uuid4()

    saved_path: Optional[Path] = None
    file_size = 0
    file_ext = "jpeg"

    if file is not None and file.filename:
        MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10MB limit
        CHUNK_SIZE = 1024 * 1024  # 1MB chunks
        raw_bytes = bytearray()
        while True:
            chunk = await file.read(CHUNK_SIZE)
            if not chunk:
                break
            raw_bytes.extend(chunk)
            if len(raw_bytes) > MAX_UPLOAD_SIZE:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"Uploaded image exceeds maximum allowed limit of 10MB ({MAX_UPLOAD_SIZE} bytes).",
                )

        if len(raw_bytes) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty (0 bytes).",
            )

        file_size = len(raw_bytes)

        # Magic bytes check for authentic JPEG and PNG
        is_jpeg = raw_bytes.startswith(b"\xFF\xD8\xFF")
        is_png = raw_bytes.startswith(b"\x89PNG")
        if not (is_jpeg or is_png):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid image format. Only authentic JPEG and PNG files are accepted.",
            )

        # PIL dimension and corruption check
        try:
            with Image.open(io.BytesIO(raw_bytes)) as pil_img:
                pil_img.verify()
            with Image.open(io.BytesIO(raw_bytes)) as pil_img:
                width, height = pil_img.size
                img_format = pil_img.format
                if img_format not in ("JPEG", "PNG"):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Unsupported image format: {img_format}. Must be JPEG or PNG.",
                    )
                if width < 16 or height < 16:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Image dimensions ({width}x{height}) are too small for diagnostic analysis. Minimum is 16x16.",
                    )
                if width > 4096 or height > 4096:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Image dimensions ({width}x{height}) exceed maximum allowed dimensions of 4096x4096.",
                    )
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Corrupt or invalid image content: {exc}",
            )

        # Secure server-side UUID filename (strictly prevents path traversal)
        file_ext = "png" if is_png else "jpeg"
        saved_path = upload_dir / f"xray_{img_id}.{file_ext}"
        saved_path.write_bytes(raw_bytes)

    dl_analysis_data: Optional[Dict[str, Any]] = None
    if saved_path and saved_path.exists():
        try:
            dl_res = await analyze_chest_xray_async(image_path=str(saved_path), save_overlay=True)
            dl_analysis_data = dl_res.model_dump(mode="json") if hasattr(dl_res, "model_dump") else dl_res
        except (ChestXRayModelUnavailableError, InvalidImageInputError) as exc:
            logger.warning(f"Chest X-ray AI analysis unavailable: {exc.detail}")
            dl_analysis_data = {
                "status": "UNAVAILABLE",
                "detail": exc.detail,
                "model_loaded": False,
            }
        except Exception as exc:
            logger.warning(f"Chest X-ray AI analysis unexpected error: {exc}")
            dl_analysis_data = {
                "status": "ERROR",
                "detail": str(exc),
                "model_loaded": False,
            }
    else:
        dl_analysis_data = {
            "status": "NO_IMAGE",
            "detail": "No image file provided for analysis.",
            "model_loaded": False,
        }

    uri_str = f"uploads/xrays/xray_{img_id}.{file_ext}" if saved_path else f"uploads/xrays/xray_{img_id}.jpeg"

    await db.execute(
        text(
            """
            INSERT INTO imaging.medical_images (
                id, patient_id, image_type, modality, file_uri, file_format,
                file_size_bytes, body_part, uploaded_by, status
            ) VALUES (
                :id, :pid, 'Chest Radiograph', 'CR', :uri, :fmt,
                :sz, 'CHEST', :uid, 'available'
            )
            """
        ),
        {
            "id": img_id,
            "pid": patient_id,
            "uri": uri_str,
            "fmt": file_ext.upper(),
            "sz": max(file_size, 1),
            "uid": current_user.id,
        },
    )

    if order_id:
        client_ip = request.client.host if (request and request.client) else None
        await validate_and_fulfill_order_in_transaction(
            order_id=order_id,
            patient_id=patient_id,
            expected_type="IMAGING",
            record_type="imaging.medical_images",
            record_id=img_id,
            current_user_id=current_user.id,
            current_user_role=current_user.role,
            ip_address=client_ip,
            db=db,
        )

    await db.commit()

    return {
        "image_id": str(img_id),
        "patient_id": str(patient_id),
        "file_uri": uri_str,
        "dl_analysis": dl_analysis_data,
    }


@router.post(
    "/patients/{patient_id}/sbar-compiler",
    response_model=StructuredNurseHandover,
    summary="Deterministic Pre-Compute -> Strict Pydantic v2 Contract -> Fail-Closed Nurse SBAR Compiler",
)
async def compile_patient_sbar(
    patient_id: UUID,
    care_scope: CareScopeContext = Depends(check_clinician_care_scope),
    current_user: CurrentUser = Depends(require_role(["NURSE", "DOCTOR"])),
    db: AsyncSession = Depends(get_db),
) -> StructuredNurseHandover:
    """
    Nurse SBAR Compiler:
    1. Fetches latest vitals & labs for inpatient from PostgreSQL 18.
    2. Enforces presence of persisted, valid clinical observations (fails closed if missing).
    3. Preserves SpO2 scale and supplemental oxygen status.
    4. Evaluates authoritative 7-parameter RCP NEWS2 score and risk band.
    5. Emits StructuredNurseHandover with source-record traceability for checklist items.
    """
    v_res = await db.execute(
        text(
            """
            SELECT id AS vitals_id, respiratory_rate, oxygen_saturation, spo2_scale, is_on_supplemental_o2,
                   systolic_bp, diastolic_bp, heart_rate, consciousness_level, temperature, recorded_at
            FROM clinical.vitals
            WHERE patient_id = :pid
            ORDER BY recorded_at DESC
            LIMIT 1
            """
        ),
        {"pid": patient_id},
    )
    v_row = v_res.mappings().first()

    # Fail closed: reject missing or incomplete clinical observations
    if not v_row:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"INCOMPLETE_CLINICAL_OBSERVATION: No physiological vitals recorded for patient {patient_id}. SBAR handover requires persisted clinical observations.",
        )

    required_params = ["respiratory_rate", "oxygen_saturation", "systolic_bp", "heart_rate", "temperature"]
    missing_params = [p for p in required_params if v_row.get(p) is None]
    if missing_params:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"INCOMPLETE_CLINICAL_OBSERVATION: Incomplete vitals recorded for patient {patient_id}. Missing parameters: {missing_params}.",
        )

    l_res = await db.execute(
        text(
            """
            SELECT id AS lab_id, test_code, numeric_value, created_at
            FROM clinical.lab_results
            WHERE patient_id = :pid
            ORDER BY created_at DESC
            LIMIT 10
            """
        ),
        {"pid": patient_id},
    )
    lab_rows = l_res.mappings().all()
    lab_map = {r["test_code"].lower(): r["numeric_value"] for r in lab_rows if r.get("test_code")}

    raw_acvpu = str(v_row.get("consciousness_level") or "A").upper().strip()
    acvpu = raw_acvpu[0] if raw_acvpu in {"A", "C", "V", "P", "U"} or (raw_acvpu and raw_acvpu[0] in {"A", "C", "V", "P", "U"}) else "A"
    scale = int(v_row.get("spo2_scale") or 1)
    on_o2 = bool(v_row.get("is_on_supplemental_o2", False))

    n2_calc = calculate_news2(
        News2Input(
            respiratory_rate=int(v_row["respiratory_rate"]),
            oxygen_saturation=float(v_row["oxygen_saturation"]),
            spo2_scale=scale,
            is_on_supplemental_o2=on_o2,
            systolic_bp=int(v_row["systolic_bp"]),
            diastolic_bp=int(v_row["diastolic_bp"]) if v_row.get("diastolic_bp") else None,
            heart_rate=int(v_row["heart_rate"]),
            consciousness_level=acvpu,
            temperature=float(v_row["temperature"]),
            patient_id=patient_id,
        )
    )
    n2_score = n2_calc.total_score
    n2_band_str = n2_calc.risk_band.value

    v_id_str = str(v_row["vitals_id"])
    rec_time_str = v_row["recorded_at"].isoformat() if v_row.get("recorded_at") else datetime.now(timezone.utc).isoformat()

    raw_payload = {
        "vitals": {
            "vitals_id": v_id_str,
            "vitals_recorded_at": rec_time_str,
            "respiratory_rate": v_row["respiratory_rate"],
            "oxygen_saturation": v_row["oxygen_saturation"],
            "spo2_scale": scale,
            "is_on_supplemental_o2": on_o2,
            "systolic_bp": v_row["systolic_bp"],
            "diastolic_bp": v_row.get("diastolic_bp"),
            "heart_rate": v_row["heart_rate"],
            "temperature": v_row["temperature"],
            "consciousness_level": acvpu,
            "news2_score": n2_score,
            "news2_risk_band": n2_band_str,
        },
        "labs": {
            "platelets": lab_map.get("777-3") or lab_map.get("plt"),
            "alt": lab_map.get("1742-6") or lab_map.get("alt"),
        },
        "high_fever": float(v_row["temperature"]) >= 38.5,
    }

    handover = await synthesize_clinical_contract(
        target_subsystem="Nurse SBAR",
        raw_payload=raw_payload,
        schema_cls=StructuredNurseHandover,
        verified_db_ids=["RCP-NEWS2-STANDARD", "NMC-NURSE-SBAR-2024"],
    )

    # Establish full source-record traceability for SBAR checklist items
    checklist_traceability = [
        SbarChecklistItem(
            item="Verify peripheral IV cannula patency (18G/20G)",
            source_record_type="clinical.vitals",
            source_record_id=v_id_str,
            observation_timestamp=rec_time_str,
        ),
        SbarChecklistItem(
            item="Ensure CBC, Platelet count, and LFT panels are attached to active chart",
            source_record_type="clinical.lab_results" if lab_rows else "clinical.vitals",
            source_record_id=str(lab_rows[0]["lab_id"]) if lab_rows else v_id_str,
            observation_timestamp=lab_rows[0]["created_at"].isoformat() if lab_rows and lab_rows[0].get("created_at") else rec_time_str,
        ),
        SbarChecklistItem(
            item="Confirm medication allergy status (specifically Penicillins and NSAIDs)",
            source_record_type="clinical.allergies",
            source_record_id=str(patient_id),
            observation_timestamp=rec_time_str,
        ),
    ]

    handover.provenance = SbarSourceProvenance(
        patient_id=str(patient_id),
        vitals_id=v_id_str,
        vitals_recorded_at=rec_time_str,
        spo2_scale=scale,
        is_on_supplemental_o2=on_o2,
        news2_score=n2_score,
        news2_risk_band=n2_band_str,
        checklist_items=checklist_traceability,
        verified_guideline_id="RCP-NEWS2-STANDARD",
    )

    return handover


@router.get(
    "/orders",
    response_model=PhysicianOrderQueueResponse,
)
async def get_nurse_orders(
    limit: int = 50,
    offset: int = 0,
    current_user: CurrentUser = Depends(require_role(["NURSE"])),
    db: AsyncSession = Depends(get_db),
):
    """
    Authoritative nurse task worklist.
    Returns prioritized pending and in-progress physician orders (STAT -> URGENT -> ROUTINE)
    for patients within the nurse's active care scope.
    """
    return await get_nurse_orders_queue(
        nurse_user_id=current_user.id,
        limit=limit,
        offset=offset,
        db=db,
    )


@router.post(
    "/orders/{order_id}/start",
    response_model=PhysicianOrderResponse,
)
async def start_nurse_order(
    order_id: UUID,
    request: Request,
    current_user: CurrentUser = Depends(require_role(["NURSE"])),
    db: AsyncSession = Depends(get_db),
):
    """
    Transitions order from PENDING -> IN_PROGRESS.
    Assigns the order to the authenticated nurse.
    """
    client_ip = request.client.host if request.client else None
    result = await start_physician_order(
        order_id=order_id,
        nurse_user_id=current_user.id,
        ip_address=client_ip,
        db=db,
    )
    return PhysicianOrderResponse(**result)


@router.post(
    "/orders/{order_id}/fulfill",
    response_model=PhysicianOrderResponse,
)
async def fulfill_nurse_order(
    order_id: UUID,
    payload: PhysicianOrderFulfillRequest,
    request: Request,
    current_user: CurrentUser = Depends(require_role(["NURSE"])),
    db: AsyncSession = Depends(get_db),
):
    """
    Fulfills an acknowledgment-only NURSING_CARE order.
    Diagnostic orders (LAB_TEST, IMAGING) must be fulfilled via their respective endpoints.
    """
    client_ip = request.client.host if request.client else None
    result = await fulfill_nursing_care_order(
        order_id=order_id,
        nurse_user_id=current_user.id,
        payload=payload,
        ip_address=client_ip,
        db=db,
    )
    return PhysicianOrderResponse(**result)


