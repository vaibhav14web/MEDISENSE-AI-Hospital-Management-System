"""
backend/app/routers/patient.py
Patient Portal endpoints.
Enforces BOLA patient self-scoping, deterministic emergency red-flag triage circuit-breaker,
and live PostgreSQL 18 queries for overview, vitals, labs, verified diagnoses, prescriptions, and appointments.
"""
from datetime import datetime, timedelta, timezone
import logging
import re
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID, uuid4

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.safety.percentage_leakage_validator import (
    ZeroProbabilitiesViolation,
    validate_no_prohibited_percentages,
)

from backend.app.ai.llm_consent import check_cloud_consent
from backend.app.ai.llm_orchestrator import (
    LLMModelUnavailableError,
    LLMOutputValidationError,
    PatientTriageStructuredOutput,
    llm_orchestrator,
)
from backend.app.ai.rag_hybrid import hybrid_rag_search
from backend.app.auth.dependencies import get_current_patient_id, get_current_user
from backend.app.db.session import get_db
from backend.app.services.appointment_service import (
    cancel_patient_appointment,
    check_idempotency_key,
    compute_request_hash,
    execute_booking_transaction,
    normalize_and_validate_datetime,
    reschedule_patient_appointment,
    verify_doctor_and_availability,
    verify_patient_eligibility,
)
from backend.app.schemas.triage import (
    ConversationalTriageRequest,
    ConversationalTriageResponse,
    PROHIBITED_HEDGING_PATTERN,
    QuickReplyChip,
    TriageAssessment,
)
from backend.app.safety.emergency_escalation import persist_emergency_escalation
from backend.app.safety.news2_rcp import News2Input, calculate_news2
from backend.app.safety.triage_red_flags import (
    TriageRedFlagsInput,
    UrgencyLevel,
    evaluate_and_persist_triage_red_flags,
)

logger = logging.getLogger("ai_hms.routers.patient")

router = APIRouter(prefix="/api/v1/patient", tags=["Patient"])


class PatientTriageChatRequest(BaseModel):
    message: str = Field(..., description="Patient symptom narrative in English or Hinglish")
    symptoms: List[str] = Field(default_factory=list, description="Optional symptom codes")
    patient_id: Optional[UUID] = Field(
        default=None,
        description="Optional client-supplied patient ID. Must match authenticated patient or returns BOLA 403.",
    )
    requested_provider: Optional[Literal["ollama", "gemini"]] = Field(
        default=None,
        description="Optional provider override. 'gemini' requires explicit patient cloud consent.",
    )


class PatientTriageChatResponse(BaseModel):
    patient_id: UUID
    urgency_level: UrgencyLevel
    is_red_flag_triggered: bool
    is_emergency_breaker_active: bool
    slot_booking_blocked: bool
    escalate_to_doctor: bool
    triggered_rules: List[str]
    extracted_symptom_codes: List[str]
    recommended_department: str
    patient_emergency_banner: Optional[str] = None
    escalation_id: Optional[UUID] = None
    escalation_persisted: bool = Field(
        default=False,
        description="Whether the emergency escalation record was committed to the database.",
    )
    escalation_status: Literal["NONE", "COMMITTED", "PERSISTENCE_FAILED"] = Field(
        default="NONE",
        description="Persistence lifecycle status of the emergency escalation.",
    )
    persistence_error: Optional[str] = Field(
        default=None,
        description="Operational error code if persistence failed.",
    )
    clinician_notification_status: Literal[
        "NONE",
        "COMMITTED_TO_NURSE_QUEUE",
        "NOTIFICATION_FAILED",
    ] = Field(
        default="NONE",
        description="Delivery status of the clinician notification.",
    )
    ambulance_dispatch_status: Literal[
        "NONE",
        "CONTACT_PROVIDED",
        "DISPATCHED",
    ] = Field(
        default="NONE",
        description="Ambulance dispatch status.",
    )
    empathetic_patient_message: str = Field(
        default="Thank you for sharing your symptoms. Please review the triage guidance below."
    )
    self_care_precautions: List[str] = Field(default_factory=list)
    red_flag_watch_signs: List[str] = Field(default_factory=list)
    assessment_source: Literal[
        "AI_LLM3_STRUCTURED",
        "DETERMINISTIC_EMERGENCY_CIRCUIT_BREAKER",
        "MODEL_UNAVAILABLE",
    ] = Field(default="AI_LLM3_STRUCTURED")
    ai_assessment_available: bool = Field(default=True)
    cited_sources: List[Any] = Field(default_factory=list)

    @field_validator("empathetic_patient_message")
    @classmethod
    def assert_zero_raw_percentages(cls, v: str) -> str:
        # Zero Probabilities Guard (CLIN-002)
        validate_no_prohibited_percentages(v, "empathetic_patient_message")
        return v

    @field_validator("patient_emergency_banner")
    @classmethod
    def assert_zero_raw_percentages_banner(cls, v: Optional[str]) -> Optional[str]:
        # Zero Probabilities Guard (CLIN-002)
        if v:
            validate_no_prohibited_percentages(v, "patient_emergency_banner")
        return v

    @field_validator("self_care_precautions", "red_flag_watch_signs", mode="after")
    @classmethod
    def assert_zero_percentages_in_lists(cls, items: List[str]) -> List[str]:
        # Zero Probabilities Guard (CLIN-002)
        for item in items:
            validate_no_prohibited_percentages(item, "list_item")
        return items


class PatientAppointmentCreateRequest(BaseModel):
    doctor_id: Optional[UUID] = None
    scheduled_at: Optional[datetime] = None
    reason: str = Field(default="OPD Consultation", max_length=255)
    notes: Optional[str] = Field(default=None, max_length=1000)
    idempotency_key: Optional[str] = Field(default=None, max_length=128)


class PatientAppointmentRescheduleRequest(BaseModel):
    scheduled_at: datetime
    reason: Optional[str] = Field(default=None, max_length=255)
    idempotency_key: Optional[str] = Field(default=None, max_length=128)


class PatientAppointmentCancelRequest(BaseModel):
    reason: Optional[str] = Field(default="Patient cancellation", max_length=255)


@router.get("/me/overview")
async def get_patient_overview(
    patient_id_query: Optional[str] = Query(
        default=None,
        alias="patient_id",
        description="Optional client parameter (ignored by BOLA guard; patient_id is resolved strictly from JWT)",
    ),
    resolved_patient_id: UUID = Depends(get_current_patient_id),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Returns authenticated patient's complete live clinical overview from PostgreSQL 18.
    Strictly derives patient_id from JWT; client-supplied patient_id parameters are ignored.
    Never exposes unverified AI disease probabilities.
    """
    # 1. Patient profile
    prof_res = await db.execute(
        text(
            """
            SELECT p.id, p.date_of_birth, p.gender, p.blood_group, p.phone, p.address,
                   u.first_name, u.last_name, u.email
            FROM clinical.patients p
            JOIN auth.users u ON u.id = p.user_id
            WHERE p.id = :pid
            """
        ),
        {"pid": resolved_patient_id},
    )
    prof_row = prof_res.mappings().first()
    profile = None
    if prof_row:
        profile = {
            "patient_id": str(prof_row["id"]),
            "first_name": prof_row["first_name"],
            "last_name": prof_row["last_name"],
            "full_name": f"{prof_row['first_name']} {prof_row['last_name']}".strip(),
            "email": prof_row["email"],
            "date_of_birth": str(prof_row["date_of_birth"]) if prof_row["date_of_birth"] else None,
            "gender": prof_row["gender"],
            "blood_group": prof_row["blood_group"],
            "phone": prof_row["phone"],
            "address": prof_row["address"],
        }

    # 2. Latest vitals + 7-parameter RCP NEWS2
    vit_res = await db.execute(
        text(
            """
            SELECT id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp,
                   oxygen_saturation, weight, height, is_on_supplemental_o2,
                   consciousness_level, spo2_scale, recorded_at
            FROM clinical.vitals
            WHERE patient_id = :pid
            ORDER BY recorded_at DESC
            LIMIT 1
            """
        ),
        {"pid": resolved_patient_id},
    )
    vit_row = vit_res.mappings().first()
    latest_vitals = None
    if vit_row:
        rr = int(vit_row["respiratory_rate"] or 16)
        spo2 = float(vit_row["oxygen_saturation"] or 98.0)
        scale = int(vit_row["spo2_scale"] or 1)
        supp_o2 = bool(vit_row["is_on_supplemental_o2"])
        sbp = int(vit_row["systolic_bp"] or 120)
        dbp = int(vit_row["diastolic_bp"] or 80) if vit_row["diastolic_bp"] else None
        hr = int(vit_row["heart_rate"] or 76)
        acvpu = str(vit_row["consciousness_level"] or "A")
        temp = float(vit_row["temperature"] or 37.0)
        news2_calc = calculate_news2(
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
        h_cm = float(vit_row["height"]) if vit_row["height"] else None
        w_kg = float(vit_row["weight"]) if vit_row["weight"] else None
        bmi = round(w_kg / ((h_cm / 100.0) ** 2), 1) if (h_cm and w_kg and h_cm > 0) else None
        latest_vitals = {
            "id": str(vit_row["id"]),
            "respiratory_rate": rr,
            "oxygen_saturation": spo2,
            "spo2_scale": scale,
            "is_on_supplemental_o2": supp_o2,
            "systolic_bp": sbp,
            "diastolic_bp": dbp,
            "heart_rate": hr,
            "consciousness_level": acvpu,
            "temperature": temp,
            "height_cm": h_cm,
            "weight_kg": w_kg,
            "bmi": bmi,
            "recorded_at": vit_row["recorded_at"].isoformat() if vit_row["recorded_at"] else None,
            "news2": news2_calc.model_dump(mode="json"),
        }

    # 3. Completed Lab Results
    lab_res = await db.execute(
        text(
            """
            SELECT id, test_name, test_code, result_value, numeric_value, unit,
                   reference_range, abnormal_flag, performed_at
            FROM clinical.lab_results
            WHERE patient_id = :pid
            ORDER BY performed_at DESC
            LIMIT 12
            """
        ),
        {"pid": resolved_patient_id},
    )
    lab_results = [
        {
            "id": str(r["id"]),
            "test_name": r["test_name"],
            "test_code": r["test_code"],
            "result_value": r["result_value"],
            "numeric_value": float(r["numeric_value"]) if r["numeric_value"] is not None else None,
            "unit": r["unit"],
            "reference_range": r["reference_range"],
            "abnormal_flag": bool(r["abnormal_flag"]),
            "performed_at": r["performed_at"].isoformat() if r["performed_at"] else None,
        }
        for r in lab_res.mappings().all()
    ]

    # 4. Doctor-Verified Diagnoses (clinical.diagnoses)
    diag_res = await db.execute(
        text(
            """
            SELECT d.id, d.diagnosis_code, d.coding_system, d.diagnosis_name,
                   d.description, d.status, d.diagnosed_at,
                   u.first_name AS doc_first, u.last_name AS doc_last
            FROM clinical.diagnoses d
            LEFT JOIN hospital.doctors doc ON doc.id = d.diagnosed_by
            LEFT JOIN auth.users u ON u.id = doc.user_id
            WHERE d.patient_id = :pid
            ORDER BY d.diagnosed_at DESC
            LIMIT 10
            """
        ),
        {"pid": resolved_patient_id},
    )
    verified_diagnoses = [
        {
            "id": str(r["id"]),
            "diagnosis_code": r["diagnosis_code"],
            "coding_system": r["coding_system"],
            "diagnosis_name": r["diagnosis_name"],
            "description": r["description"],
            "status": r["status"],
            "diagnosed_at": r["diagnosed_at"].isoformat() if r["diagnosed_at"] else None,
            "doctor_name": (
                f"Dr. {r['doc_first']} {r['doc_last']}".strip()
                if r["doc_first"]
                else "Attending Physician"
            ),
        }
        for r in diag_res.mappings().all()
    ]

    # 5. Active Prescriptions
    rx_res = await db.execute(
        text(
            """
            SELECT p.id, p.dosage, p.frequency, p.route, p.duration, p.instructions,
                   p.start_date, p.end_date, p.status,
                   m.name AS medication_name, m.generic_name, m.drug_class
            FROM clinical.prescriptions p
            JOIN pharmacy.medications m ON m.id = p.medication_id
            WHERE p.patient_id = :pid
            ORDER BY p.created_at DESC
            LIMIT 10
            """
        ),
        {"pid": resolved_patient_id},
    )
    active_prescriptions = [
        {
            "id": str(r["id"]),
            "medication_name": r["medication_name"],
            "generic_name": r["generic_name"],
            "drug_class": r["drug_class"],
            "dosage": r["dosage"],
            "frequency": r["frequency"],
            "route": r["route"],
            "duration": r["duration"],
            "instructions": r["instructions"],
            "start_date": str(r["start_date"]) if r["start_date"] else None,
            "status": r["status"],
        }
        for r in rx_res.mappings().all()
    ]

    # 6. Active Allergies
    alg_res = await db.execute(
        text(
            """
            SELECT id, allergen, allergen_type, drug_class, severity, reaction, status
            FROM clinical.allergies
            WHERE patient_id = :pid AND status = 'active'
            """
        ),
        {"pid": resolved_patient_id},
    )
    active_allergies = [
        {
            "id": str(r["id"]),
            "allergen": r["allergen"],
            "allergen_type": r["allergen_type"],
            "drug_class": r["drug_class"],
            "severity": r["severity"],
            "reaction": r["reaction"],
        }
        for r in alg_res.mappings().all()
    ]

    # 7. Active Emergency Escalation check
    esc_res = await db.execute(
        text(
            """
            SELECT id, triggered_by_rule, urgency_level, status, created_at
            FROM clinical.triage_escalations
            WHERE patient_id = :pid AND status = 'unacknowledged' AND urgency_level = 'EMERGENCY'
            ORDER BY created_at DESC
            LIMIT 1
            """
        ),
        {"pid": resolved_patient_id},
    )
    esc_row = esc_res.mappings().first()
    active_emergency_escalation = (
        {
            "id": str(esc_row["id"]),
            "triggered_by_rule": esc_row["triggered_by_rule"],
            "urgency_level": esc_row["urgency_level"],
            "status": esc_row["status"],
            "created_at": esc_row["created_at"].isoformat() if esc_row["created_at"] else None,
        }
        if esc_row
        else None
    )

    # 8. Upcoming Appointments & Available Doctors
    appt_res = await db.execute(
        text(
            """
            SELECT a.id, a.scheduled_at, a.status, a.reason,
                   u.first_name AS doc_first, u.last_name AS doc_last,
                   d.specialization, dep.name AS department_name
            FROM hospital.appointments a
            JOIN hospital.doctors d ON d.id = a.doctor_id
            JOIN auth.users u ON u.id = d.user_id
            LEFT JOIN hospital.departments dep ON dep.id = d.department_id
            WHERE a.patient_id = :pid
            ORDER BY a.scheduled_at DESC
            LIMIT 8
            """
        ),
        {"pid": resolved_patient_id},
    )
    appointments = [
        {
            "id": str(r["id"]),
            "scheduled_at": r["scheduled_at"].isoformat() if r["scheduled_at"] else None,
            "status": r["status"],
            "reason": r["reason"],
            "doctor_name": f"Dr. {r['doc_first']} {r['doc_last']}".strip(),
            "specialization": r["specialization"],
            "department_name": r["department_name"] or "General Medicine",
        }
        for r in appt_res.mappings().all()
    ]

    docs_res = await db.execute(
        text(
            """
            SELECT d.id, d.specialization, u.first_name, u.last_name, dep.name AS department_name
            FROM hospital.doctors d
            JOIN auth.users u ON u.id = d.user_id
            LEFT JOIN hospital.departments dep ON dep.id = d.department_id
            ORDER BY u.first_name ASC
            """
        )
    )
    available_doctors = [
        {
            "id": str(r["id"]),
            "name": f"Dr. {r['first_name']} {r['last_name']}".strip(),
            "specialization": r["specialization"] or "Internal Medicine",
            "department_name": r["department_name"] or "General Medicine",
        }
        for r in docs_res.mappings().all()
    ]

    # 9. Uploaded Clinical Documents & Prior Records
    docs_query = await db.execute(
        text(
            """
            SELECT id, image_type, modality, file_uri, file_format, file_size_bytes, uploaded_at, metadata
            FROM imaging.medical_images
            WHERE patient_id = :pid
            ORDER BY uploaded_at DESC
            LIMIT 20
            """
        ),
        {"pid": resolved_patient_id},
    )
    uploaded_documents = [
        {
            "id": str(r["id"]),
            "image_type": r["image_type"],
            "modality": r["modality"],
            "file_uri": r["file_uri"],
            "file_format": r["file_format"],
            "file_size_bytes": r["file_size_bytes"],
            "uploaded_at": r["uploaded_at"].isoformat() if r["uploaded_at"] else None,
            "metadata": r["metadata"] or {},
        }
        for r in docs_query.mappings().all()
    ]

    return {
        "patient_id": str(resolved_patient_id),
        "status": "active",
        "bola_enforced": True,
        "profile": profile,
        "latest_vitals": latest_vitals,
        "lab_results": lab_results,
        "verified_diagnoses": verified_diagnoses,
        "active_prescriptions": active_prescriptions,
        "active_allergies": active_allergies,
        "active_emergency_escalation": active_emergency_escalation,
        "appointments": appointments,
        "available_doctors": available_doctors,
        "uploaded_documents": uploaded_documents,
    }


PATIENT_TRIAGE_SYSTEM_INSTRUCTION = (
    "You are MediSense Clinical Triage Assistant, an empathetic, safe, and highly competent AI assistant inside an Indian hospital management system (AI-HMS).\n"
    "Your role is to assess patient symptom reports safely, empathetically, and accurately.\n"
    "Strict clinical safety rules:\n"
    "1. Output is possible causes + urgency, NEVER a confirmed medical diagnosis.\n"
    "2. For mild or early symptoms (such as mild fever, slight headache, or runny nose without red flags), assign urgency ROUTINE and recommend General Medicine OPD.\n"
    "3. Zero Probabilities Rule: Never output raw probabilities, numeric likelihoods, or numbers followed by % signs to the patient.\n"
    "4. Zero Hedging Rule: Do NOT use speculative hedging words such as 'maybe', 'perhaps', 'could be', 'possibly', 'might be', 'seems like', 'appears to be', 'consider consulting', or 'should consult'. State clinical information directly and clearly (e.g. 'Common causes associated with mild fever include...', 'Proceed to consult...').\n"
    "5. In empathetic_patient_message, write a friendly and comprehensive response:\n"
    "   - Warmly acknowledge the patient's reported symptoms.\n"
    "   - Discuss common possible causes (such as seasonal viral fever, common viral illness, mild upper respiratory infection, or dehydration). Frame them clearly as possible considerations to discuss with a physician during consultation, never a definitive diagnosis.\n"
    "   - Ask 2-3 focused follow-up triage questions to help evaluate the condition (e.g., duration of fever, measured temperature, whether they have a cough, sore throat, burning during urination, or rash).\n"
    "   - Suggest scheduling a consultation with General Medicine OPD if symptoms persist.\n"
    "   - Keep the message concise (under 700 characters).\n"
    "6. In self_care_precautions, provide 3-4 practical, safe measures (e.g. oral hydration with clean boiled water or ORS, physical rest, fever tracking, avoiding unprescribed antibiotics or self-medicating).\n"
    "7. In red_flag_watch_signs, provide 3-4 critical danger signs requiring emergency care (e.g. fever > 102°F or > 3 days, breathlessness, rash, stiff neck, persistent vomiting, confusion).\n"
    "8. Citation Safety Rule: Only cite retrieved documents in cited_document_ids if the condition directly relates to the symptoms reported by the patient. Do NOT cite unrelated conditions like Urinary Tract Infections or Rubella if the patient only reported a fever without urinary symptoms or rash. If no retrieved documents are specifically relevant, leave cited_document_ids as empty [].\n"
)


async def execute_patient_triage_pipeline(
    raw_text: str,
    resolved_patient_id: UUID,
    db: AsyncSession,
    current_user: Any,
    client_patient_id: Optional[UUID] = None,
    requested_provider: Optional[Literal["ollama", "gemini"]] = None,
    symptoms: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Unified AI-001 Patient Triage Pipeline:
    1. Identity & BOLA Verification: Rejects cross-patient triage attempts with HTTP 403.
    2. Independent Deterministic Emergency Circuit-Breaker: Cardiac/respiratory red flags
       are evaluated immediately. Emergency escalation NEVER depends on the LLM.
    3. LLM-3 Structured Triage Pipeline: Queries Hybrid RAG and dispatches to LLM-3
       for genuine structured assessment with Pydantic validation.
    4. Fail-Closed Error Handling: Model timeouts, provider errors, or malformed outputs
       produce an explicit MODEL_UNAVAILABLE state without fabricating fake AI predictions.
    """
    # 1. Identity & BOLA verification
    if client_patient_id is not None and client_patient_id != resolved_patient_id:
        logger.warning(
            f"[AI-001/BOLA] Patient ID mismatch: authenticated {resolved_patient_id} vs requested {client_patient_id}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="BOLA_VIOLATION: Patient identity mismatch. You are not authorized to submit triage for another patient.",
        )

    # 2. Independent Deterministic Emergency Red-Flag Circuit Breaker
    emergency_pattern = re.compile(
        r"(chest\s*pain|seene\s*me\s*dard|seene\s*mein\s*dard|chhati\s*me\s*dard|"
        r"breathless|trouble\s*breathing|difficulty\s*breathing|shortness\s*of\s*breath|"
        r"saans\s*phulna|saans\s*phoolna|saans\s*lene\s*me\s*takleef|dam\s*phulna|"
        r"vomiting\s*blood|blood\s*in\s*vomit|khoon\s*ki\s*ulti|hematemesis|"
        r"behosh|unconscious|fainting|loss\s*of\s*consciousness|altered\s*sensorium)",
        re.IGNORECASE,
    )

    triage_in = TriageRedFlagsInput(
        patient_id=resolved_patient_id,
        symptoms=symptoms or [],
        raw_text=raw_text,
    )
    eval_res = await evaluate_and_persist_triage_red_flags(triage_in, db=db)
    is_emergency = eval_res.is_emergency_breaker_active or bool(emergency_pattern.search(raw_text))

    if is_emergency:
        rule_desc = "; ".join(eval_res.triggered_rules) if eval_res.triggered_rules else "RED_FLAG_SYMPTOM:cardiorespiratory_emergency"
        if eval_res.persistence_status is not None:
            persisted = eval_res.escalation_persisted
            esc_id = eval_res.escalation_id
            life_status = eval_res.persistence_status
            err_msg = eval_res.persistence_error
        else:
            persisted, esc_id, life_status, err_msg = await persist_emergency_escalation(
                patient_id=resolved_patient_id,
                triggered_by_rule=rule_desc,
                db=db,
                chat_session_id=None,
            )

        resp_status = "EMERGENCY" if persisted else "EMERGENCY_PERSISTENCE_FAILED"
        clin_status = "COMMITTED_TO_NURSE_QUEUE" if persisted else "NOTIFICATION_FAILED"

        banner = (
            "🚨 CRITICAL CLINICAL SAFETY ALERT: Your reported symptoms indicate a potential acute cardiorespiratory emergency. "
            "Routine outpatient appointment booking has been physically locked. Please proceed without delay to the Emergency Casualty or call 108 immediately."
            if persisted
            else (
                "🚨 CRITICAL CLINICAL SAFETY ALERT: Severe emergency symptoms detected. System alert persistence failed, "
                "but emergency safety protocols are active. Routine appointment booking is locked. Please proceed immediately to Emergency Casualty or call 108 for an ambulance."
            )
        )
        patient_msg = (
            "🚨 CRITICAL CLINICAL SAFETY ALERT: Your reported symptoms indicate a potential acute cardiorespiratory emergency. "
            "For your immediate safety, routine outpatient appointment booking has been physically locked. "
            "Please proceed without delay to the Emergency Casualty or contact emergency services immediately."
            if persisted
            else (
                "🚨 CRITICAL CLINICAL SAFETY ALERT: Severe emergency symptoms detected. Our automatic clinician alert system experienced "
                "a database persistence failure, but emergency protocols are active. Do not wait for clinician confirmation. Please dial 108 or go to the nearest emergency room immediately."
            )
        )

        return {
            "status": resp_status,
            "urgency_level": UrgencyLevel.EMERGENCY,
            "is_red_flag_triggered": True,
            "is_emergency_breaker_active": True,
            "slot_booking_blocked": True,
            "escalate_to_doctor": True,
            "escalation_persisted": persisted,
            "escalation_status": life_status,
            "escalation_id": esc_id,
            "persistence_error": err_msg,
            "clinician_notification_status": clin_status,
            "ambulance_dispatch_status": "CONTACT_PROVIDED",
            "triggered_rules": eval_res.triggered_rules or ["RED_FLAG_SYMPTOM:cardiorespiratory_emergency"],
            "extracted_symptom_codes": ["chest_pain", "dyspnea"] if bool(emergency_pattern.search(raw_text)) else (eval_res.triggered_rules or []),
            "recommended_department": "Emergency / Casualty (Call 108)",
            "patient_emergency_banner": banner,
            "empathetic_patient_message": patient_msg,
            "self_care_precautions": [
                "Do not exert yourself. Sit upright in a comfortable position.",
                "Do not consume solid foods while experiencing acute respiratory distress.",
                "Ensure an adult or caregiver is present while emergency services are en route.",
            ],
            "red_flag_watch_signs": [
                "Severe radiating chest pain or crushing sensation",
                "Inability to speak in full sentences due to shortness of breath",
                "Loss of consciousness, dizziness, or cyanosis (blue lips/fingers)",
            ],
            "assessment_source": "DETERMINISTIC_EMERGENCY_CIRCUIT_BREAKER",
            "ai_assessment_available": False,
            "cited_sources": [],
            "emergency_contacts": {"ambulance": "108", "casualty": "011-2659-3677"},
        }

    # 3. Route Non-Emergency Request Through Intended LLM-3 Structured Pipeline
    target_provider = requested_provider or llm_orchestrator.active_provider
    if target_provider == "gemini":
        await check_cloud_consent(
            patient_id=resolved_patient_id,
            provider="gemini",
            purpose="CLINICAL_TRIAGE",
            db=db,
            actor_user_id=getattr(current_user, "id", None),
            actor_role="PATIENT",
        )

    rag_docs = []
    try:
        rag_res = await hybrid_rag_search(query=raw_text, top_k=3, db=db)
        norm_query_lower = (raw_text + " " + " ".join(rag_res.matched_hinglish_terms)).lower()
        filtered_candidates = []
        for c in rag_res.top_k_results:
            focus_lower = (c.focus or "").lower()
            focus_words = [w for w in re.findall(r"[a-z]{4,}", focus_lower) if w not in ("disease", "syndrome", "disorder", "infection")]
            has_keyword_match = any(w in norm_query_lower for w in focus_words)
            if c.vector_dot_score >= 0.10 or has_keyword_match:
                filtered_candidates.append(c.model_dump())
        rag_docs = filtered_candidates
    except Exception as rag_exc:
        logger.warning(f"[AI-001] RAG search skipped or failed: {rag_exc}")

    ai_res: Optional[PatientTriageStructuredOutput] = None
    try:
        ai_res = await llm_orchestrator.generate_structured(
            prompt=raw_text,
            response_schema=PatientTriageStructuredOutput,
            system_instruction=PATIENT_TRIAGE_SYSTEM_INSTRUCTION,
            rag_candidates=rag_docs,
            patient_id=resolved_patient_id,
            requested_provider=target_provider,
            purpose="CLINICAL_TRIAGE",
            db=db,
            actor_user_id=getattr(current_user, "id", None),
            actor_role="PATIENT",
            allow_offline_fallback=False,
        )
    except (LLMModelUnavailableError, httpx.TimeoutException, httpx.ConnectError) as exc:
        logger.warning(f"[AI-001] LLM-3 service unavailable: {type(exc).__name__}")
    except (LLMOutputValidationError, ValueError) as exc:
        logger.warning(f"[AI-001] LLM-3 output malformed/invalid: {type(exc).__name__}")
    except Exception as exc:
        logger.warning(f"[AI-001] LLM-3 unexpected failure: {type(exc).__name__}")

    if ai_res is not None:
        # CLIN-002: Fail-Closed Post-Generation Percentage Validation
        try:
            validate_no_prohibited_percentages(ai_res.empathetic_patient_message, "ai_res.empathetic_patient_message")
            for p_item in ai_res.self_care_precautions:
                validate_no_prohibited_percentages(p_item, "ai_res.self_care_precautions")
            for w_item in ai_res.red_flag_watch_signs:
                validate_no_prohibited_percentages(w_item, "ai_res.red_flag_watch_signs")
        except (ZeroProbabilitiesViolation, ValueError) as val_exc:
            logger.warning(
                "[CLIN-002] Prohibited percentage detected in LLM-3 output; triggering safe fail-closed MODEL_UNAVAILABLE state."
            )
            ai_res = None

    if ai_res is not None:
        if ai_res.llm_suggested_urgency == "EMERGENCY":
            persisted, esc_id, life_status, err_msg = await persist_emergency_escalation(
                patient_id=resolved_patient_id,
                triggered_by_rule="LLM3_IDENTIFIED_EMERGENCY",
                db=db,
            )

            resp_status = "EMERGENCY" if persisted else "EMERGENCY_PERSISTENCE_FAILED"
            clin_status = "COMMITTED_TO_NURSE_QUEUE" if persisted else "NOTIFICATION_FAILED"

            banner = (
                ai_res.empathetic_patient_message
                if persisted
                else (
                    "🚨 CRITICAL CLINICAL SAFETY ALERT: Severe emergency symptoms detected. System alert persistence failed, "
                    "but emergency safety protocols are active. Routine appointment booking is locked. Please proceed immediately to Emergency Casualty or call 108 for an ambulance."
                )
            )
            patient_msg = (
                ai_res.empathetic_patient_message
                if persisted
                else (
                    "🚨 CRITICAL CLINICAL SAFETY ALERT: Severe emergency symptoms detected. Our automatic clinician alert system experienced "
                    "a database persistence failure, but emergency protocols are active. Do not wait for clinician confirmation. Please dial 108 or go to the nearest emergency room immediately."
                )
            )

            return {
                "status": resp_status,
                "urgency_level": UrgencyLevel.EMERGENCY,
                "is_red_flag_triggered": True,
                "is_emergency_breaker_active": True,
                "slot_booking_blocked": True,
                "escalate_to_doctor": True,
                "escalation_persisted": persisted,
                "escalation_status": life_status,
                "escalation_id": esc_id,
                "persistence_error": err_msg,
                "clinician_notification_status": clin_status,
                "ambulance_dispatch_status": "CONTACT_PROVIDED",
                "triggered_rules": ["LLM3_IDENTIFIED_EMERGENCY"],
                "extracted_symptom_codes": ai_res.extracted_symptom_codes,
                "recommended_department": ai_res.recommended_department or "Emergency / Casualty (Call 108)",
                "patient_emergency_banner": banner,
                "empathetic_patient_message": patient_msg,
                "self_care_precautions": ai_res.self_care_precautions,
                "red_flag_watch_signs": ai_res.red_flag_watch_signs,
                "assessment_source": "AI_LLM3_STRUCTURED",
                "ai_assessment_available": True,
                "cited_sources": [s.model_dump() if hasattr(s, "model_dump") else s for s in ai_res.cited_sources],
                "emergency_contacts": {"ambulance": "108", "casualty": "011-2659-3677"},
            }

        urgency_map = {
            "ROUTINE": UrgencyLevel.ROUTINE,
            "SOON": UrgencyLevel.SOON,
            "URGENT": UrgencyLevel.URGENT,
        }
        urgency_val = urgency_map.get(ai_res.llm_suggested_urgency, UrgencyLevel.ROUTINE)

        return {
            "status": "ASSESSMENT_READY",
            "urgency_level": urgency_val,
            "is_red_flag_triggered": False,
            "is_emergency_breaker_active": False,
            "slot_booking_blocked": False,
            "escalate_to_doctor": False,
            "escalation_persisted": False,
            "escalation_status": "NONE",
            "escalation_id": None,
            "persistence_error": None,
            "clinician_notification_status": "NONE",
            "ambulance_dispatch_status": "NONE",
            "triggered_rules": [],
            "extracted_symptom_codes": ai_res.extracted_symptom_codes,
            "recommended_department": ai_res.recommended_department or "General Medicine OPD",
            "patient_emergency_banner": None,
            "empathetic_patient_message": ai_res.empathetic_patient_message,
            "self_care_precautions": ai_res.self_care_precautions,
            "red_flag_watch_signs": ai_res.red_flag_watch_signs,
            "assessment_source": "AI_LLM3_STRUCTURED",
            "ai_assessment_available": True,
            "cited_sources": [s.model_dump() if hasattr(s, "model_dump") else s for s in ai_res.cited_sources],
            "emergency_contacts": None,
        }

    # 4. Fail-Closed Error State: Transparently indicate unavailable AI inference
    return {
        "status": "MODEL_UNAVAILABLE",
        "urgency_level": UrgencyLevel.ROUTINE,
        "is_red_flag_triggered": False,
        "is_emergency_breaker_active": False,
        "slot_booking_blocked": False,
        "escalate_to_doctor": False,
        "escalation_persisted": False,
        "escalation_status": "NONE",
        "escalation_id": None,
        "persistence_error": None,
        "clinician_notification_status": "NONE",
        "ambulance_dispatch_status": "NONE",
        "triggered_rules": [],
        "extracted_symptom_codes": [],
        "recommended_department": "General Medicine OPD",
        "patient_emergency_banner": None,
        "empathetic_patient_message": (
            "Clinical AI triage assessment is currently unavailable because the inference service is offline or did not return a valid response. "
            "Your symptoms have been screened for emergency red flags, and no acute cardiorespiratory emergency was detected. "
            "Please consult an outpatient physician directly or contact the triage nurse desk."
        ),
        "self_care_precautions": [
            "Maintain oral hydration with clean boiled water or ORS.",
            "Avoid self-medicating with unprescribed medications.",
            "Proceed to schedule an in-person OPD consultation for clinical evaluation.",
        ],
        "red_flag_watch_signs": [
            "Acute chest pain, tightness, or shortness of breath (saans phulna)",
            "High fever persisting beyond 3 days with severe headache or body ache",
            "Confusion, sudden extreme weakness, or persistent vomiting",
        ],
        "assessment_source": "MODEL_UNAVAILABLE",
        "ai_assessment_available": False,
        "cited_sources": [],
        "emergency_contacts": None,
    }


@router.post("/me/triage/message", response_model=ConversationalTriageResponse)
async def patient_conversational_triage_message(
    payload: ConversationalTriageRequest,
    resolved_patient_id: UUID = Depends(get_current_patient_id),
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ConversationalTriageResponse:
    """
    Conversational Multi-Turn Triage Endpoint (AI-001 Hardened).
    Routes patient symptom intake through the LLM-3 structured pipeline,
    maintaining deterministic cardiorespiratory emergency red-flag circuit-breakers.
    """
    session_id = payload.session_id or str(uuid4())
    raw_text = payload.message.strip()

    result = await execute_patient_triage_pipeline(
        raw_text=raw_text,
        resolved_patient_id=resolved_patient_id,
        db=db,
        current_user=current_user,
        client_patient_id=payload.patient_id,
        requested_provider=payload.requested_provider,
        symptoms=[],
    )

    # Map pipeline result into ConversationalTriageResponse
    is_emerg = result["status"] in ("EMERGENCY", "EMERGENCY_PERSISTENCE_FAILED")
    is_unavail = result["status"] == "MODEL_UNAVAILABLE"

    if is_emerg:
        chips = [
            QuickReplyChip(id="call_108", label="📞 Call 108 (Ambulance)"),
            QuickReplyChip(id="casualty_nav", label="🏥 Directions to Emergency Casualty Bay"),
        ]
        action: Literal["BOOK_OPD", "GO_TO_CASUALTY"] = "GO_TO_CASUALTY"
        urgency_assessment: Literal["ROUTINE", "MODERATE", "EMERGENCY"] = "EMERGENCY"
        guidance = (
            "Immediate physician evaluation and resuscitation monitoring required at casualty bay."
            if result["status"] == "EMERGENCY"
            else "CRITICAL ALERT: System alert persistence failed. Proceed immediately to Casualty or dial 108."
        )
        doctor_type = "Emergency Physician"
    elif is_unavail:
        chips = [
            QuickReplyChip(id="book_opd", label="📅 Book OPD Consultation"),
            QuickReplyChip(id="retry_triage", label="🔄 Retry Triage Inquiry"),
        ]
        action = "BOOK_OPD"
        urgency_assessment = "ROUTINE"
        guidance = "Proceed to schedule an in-person OPD consultation for clinical evaluation."
        doctor_type = "General Physician"
    else:
        chips = [
            QuickReplyChip(id="book_opd", label="📅 Book OPD Consultation"),
            QuickReplyChip(id="hydration_tips", label="💧 Hydration & Home Care"),
            QuickReplyChip(id="red_flags", label="⚠️ Red Flag Warning Signs"),
        ]
        action = "BOOK_OPD"
        urgency_assessment = "MODERATE"
        guidance = "Proceed to schedule an in-person OPD consultation for clinical evaluation."
        doctor_type = "General Physician"

    assessment_obj = TriageAssessment(
        recommended_department=result["recommended_department"],
        suggested_doctor_type=doctor_type,
        urgency=urgency_assessment,
        friendly_guidance=guidance,
        recommended_action=action,
    )

    # Ensure assistant_message adheres to length <= 800 and contains no prohibited hedging terms
    raw_patient_msg = str(result.get("patient_emergency_banner") or result.get("empathetic_patient_message") or "Triage evaluation completed.")
    sanitized_patient_msg = PROHIBITED_HEDGING_PATTERN.sub("can be", raw_patient_msg)
    if len(sanitized_patient_msg) > 790:
        sanitized_patient_msg = sanitized_patient_msg[:787] + "..."

    return ConversationalTriageResponse(
        session_id=session_id,
        status=result["status"],
        assessment_source=result["assessment_source"],
        ai_assessment_available=result["ai_assessment_available"],
        escalation_persisted=result.get("escalation_persisted", False),
        escalation_status=result.get("escalation_status", "NONE"),
        escalation_id=result.get("escalation_id"),
        persistence_error=result.get("persistence_error"),
        clinician_notification_status=result.get("clinician_notification_status", "NONE"),
        ambulance_dispatch_status=result.get("ambulance_dispatch_status", "NONE"),
        assistant_message=sanitized_patient_msg,
        quick_reply_chips=chips,
        assessment=assessment_obj,
        emergency_contacts=result["emergency_contacts"],
        symptoms=result["extracted_symptom_codes"],
        self_care_precautions=result["self_care_precautions"],
        red_flag_watch_signs=result["red_flag_watch_signs"],
        cited_sources=result["cited_sources"],
    )


@router.post("/me/triage-chat", response_model=PatientTriageChatResponse)
async def patient_triage_chat(
    payload: PatientTriageChatRequest,
    resolved_patient_id: UUID = Depends(get_current_patient_id),
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PatientTriageChatResponse:
    """
    Patient Triage Chat Endpoint (AI-001 Hardened).
    Evaluates patient narrative through the LLM-3 structured pipeline,
    maintaining deterministic cardiorespiratory emergency red-flag circuit-breakers.
    """
    raw_text = payload.message.strip()

    result = await execute_patient_triage_pipeline(
        raw_text=raw_text,
        resolved_patient_id=resolved_patient_id,
        db=db,
        current_user=current_user,
        client_patient_id=payload.patient_id,
        requested_provider=payload.requested_provider,
        symptoms=payload.symptoms,
    )

    return PatientTriageChatResponse(
        patient_id=resolved_patient_id,
        urgency_level=result["urgency_level"],
        is_red_flag_triggered=result["is_red_flag_triggered"],
        is_emergency_breaker_active=result["is_emergency_breaker_active"],
        slot_booking_blocked=result["slot_booking_blocked"],
        escalate_to_doctor=result["escalate_to_doctor"],
        triggered_rules=result["triggered_rules"],
        extracted_symptom_codes=result["extracted_symptom_codes"],
        recommended_department=result["recommended_department"],
        patient_emergency_banner=result["patient_emergency_banner"],
        escalation_id=result["escalation_id"],
        escalation_persisted=result.get("escalation_persisted", False),
        escalation_status=result.get("escalation_status", "NONE"),
        persistence_error=result.get("persistence_error"),
        clinician_notification_status=result.get("clinician_notification_status", "NONE"),
        ambulance_dispatch_status=result.get("ambulance_dispatch_status", "NONE"),
        empathetic_patient_message=result["empathetic_patient_message"],
        self_care_precautions=result["self_care_precautions"],
        red_flag_watch_signs=result["red_flag_watch_signs"],
        assessment_source=result["assessment_source"],
        ai_assessment_available=result["ai_assessment_available"],
        cited_sources=result["cited_sources"],
    )


@router.post("/me/appointments", status_code=status.HTTP_201_CREATED)
async def book_patient_appointment(
    payload: PatientAppointmentCreateRequest,
    response: Response,
    resolved_patient_id: UUID = Depends(get_current_patient_id),
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    x_idempotency_key: Optional[str] = Header(default=None, alias="X-Idempotency-Key"),
    idempotency_key_header: Optional[str] = Header(default=None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    """
    Books a conflict-free OPD appointment in `hospital.appointments` (APPT-002).
    Enforces server-side date/time validation, doctor availability schedule matching,
    idempotency replay/mismatch checks, and row-level locking concurrency control.
    Blocked with HTTP 409 if an active EMERGENCY circuit-breaker escalation exists.
    """
    effective_idempotency_key = (
        payload.idempotency_key or x_idempotency_key or idempotency_key_header
    )

    # 1. Verify patient eligibility (exists, active, emergency circuit-breaker fail-closed) FIRST
    pat_record = await verify_patient_eligibility(db, resolved_patient_id)
    user_id = current_user.id if hasattr(current_user, "id") else pat_record["user_id"]

    # 2. Normalize and validate requested scheduled_at
    sched_utc, sched_local = normalize_and_validate_datetime(payload.scheduled_at)

    # 3. Verify doctor exists, is active, and is available for this slot
    doctor_id, slot_duration = await verify_doctor_and_availability(db, payload.doctor_id, sched_local)

    # 4. Canonical request hash for idempotency validation
    request_hash = compute_request_hash(
        doctor_id=doctor_id,
        sched_utc=sched_utc,
        reason=payload.reason,
        notes=payload.notes,
    )

    # 5. Check if idempotency key was previously processed
    cached_replay = await check_idempotency_key(
        db=db,
        patient_id=resolved_patient_id,
        idempotency_key=effective_idempotency_key,
        expected_hash=request_hash,
    )
    if cached_replay is not None:
        cached_status, cached_body = cached_replay
        response.status_code = cached_status
        return cached_body

    # 6. Execute safe transactional booking with row-level locks and conflict detection
    return await execute_booking_transaction(
        db=db,
        patient_id=resolved_patient_id,
        doctor_id=doctor_id,
        sched_utc=sched_utc,
        reason=payload.reason.strip(),
        notes=payload.notes,
        user_id=user_id,
        idempotency_key=effective_idempotency_key,
        request_hash=request_hash,
        slot_duration=slot_duration,
    )


@router.post("/me/appointments/{appointment_id}/cancel")
async def cancel_my_appointment(
    appointment_id: UUID,
    payload: Optional[PatientAppointmentCancelRequest] = None,
    resolved_patient_id: UUID = Depends(get_current_patient_id),
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Cancels an active appointment owned by the authenticated patient.
    Atomically releases the doctor's appointment slot and preserves an audit trail.
    """
    user_id = current_user.id if hasattr(current_user, "id") else current_user["id"]
    cancel_reason = payload.reason if payload else "Cancelled by patient via Patient Portal"
    return await cancel_patient_appointment(
        db=db,
        appointment_id=appointment_id,
        patient_id=resolved_patient_id,
        user_id=user_id,
        reason=cancel_reason,
    )


@router.get("/doctors/{doctor_id}/availability")
async def get_doctor_availability_slots(
    doctor_id: UUID,
    target_date: str = Query(
        ...,
        alias="date",
        description="Target local hospital date in YYYY-MM-DD format (within 90-day horizon).",
    ),
    resolved_patient_id: UUID = Depends(get_current_patient_id),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Returns available and booked OPD appointment slots for a physician on a given date (APPT-003).
    """
    from datetime import date as date_type
    from backend.app.services.appointment_slot_discovery import get_doctor_available_slots

    try:
        parsed_date = date_type.fromisoformat(target_date.strip())
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_DATE_FORMAT",
                "message": "Query parameter 'date' must be a valid ISO date (YYYY-MM-DD).",
            },
        ) from exc

    return await get_doctor_available_slots(
        db=db,
        doctor_id=doctor_id,
        target_date=parsed_date,
    )


@router.post("/me/appointments/{appointment_id}/reschedule")
async def reschedule_my_appointment(
    appointment_id: UUID,
    payload: PatientAppointmentRescheduleRequest,
    resolved_patient_id: UUID = Depends(get_current_patient_id),
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    x_idempotency_key: Optional[str] = Header(default=None, alias="X-Idempotency-Key"),
    idempotency_key_header: Optional[str] = Header(default=None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    """
    Reschedules an active appointment to a new date and time slot.
    Validates physician availability, enforces idempotency replay/mismatch checks,
    and releases previous slot transactionally.
    """
    effective_idempotency_key = (
        payload.idempotency_key or x_idempotency_key or idempotency_key_header
    )
    user_id = current_user.id if hasattr(current_user, "id") else current_user["id"]
    return await reschedule_patient_appointment(
        db=db,
        appointment_id=appointment_id,
        patient_id=resolved_patient_id,
        user_id=user_id,
        new_scheduled_at=payload.scheduled_at,
        reason=payload.reason,
        idempotency_key=effective_idempotency_key,
    )


# ============================================================================
# SEC-003: Patient Cloud LLM Consent Management Endpoints
# ============================================================================

class PatientCloudConsentRequest(BaseModel):
    provider: str = Field(default="gemini", description="Target cloud provider ('gemini' or 'cloud_llm')")
    purpose: str = Field(default="ALL_PURPOSES", description="Consent purpose: 'CLINICAL_TRIAGE', 'CLINICAL_SUMMARY', or 'ALL_PURPOSES'")
    consent_policy_version: str = Field(default="v1.0", description="Accepted consent policy version")
    explicit_consent_given: bool = Field(..., description="Must be explicitly True")


class PatientCloudConsentRevokeRequest(BaseModel):
    provider: str = Field(default="gemini", description="Target cloud provider to revoke")


@router.post("/me/consent/cloud", summary="Grant explicit consent for external cloud LLM processing")
async def grant_patient_cloud_consent(
    payload: PatientCloudConsentRequest,
    resolved_patient_id: UUID = Depends(get_current_patient_id),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Records informed, explicit, revocable patient consent for cloud LLM processing.
    Stored metadata-only in clinical.patient_cloud_consents with immutable audit trail.
    """
    if not payload.explicit_consent_given:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="INVALID_CONSENT: explicit_consent_given must be True.",
        )

    from backend.app.ai.llm_consent import grant_cloud_consent

    # Resolve user ID for audit log
    u_res = await db.execute(
        text("SELECT user_id FROM clinical.patients WHERE id = :pid"),
        {"pid": resolved_patient_id},
    )
    u_row = u_res.first()
    actor_id = u_row[0] if u_row else resolved_patient_id

    return await grant_cloud_consent(
        patient_id=resolved_patient_id,
        provider=payload.provider,
        purpose=payload.purpose,
        consent_policy_version=payload.consent_policy_version,
        db=db,
        actor_user_id=actor_id,
        actor_role="PATIENT",
    )


@router.post("/me/consent/cloud/revoke", summary="Revoke patient consent for external cloud LLM processing")
async def revoke_patient_cloud_consent(
    payload: PatientCloudConsentRevokeRequest,
    resolved_patient_id: UUID = Depends(get_current_patient_id),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Immediately revokes patient consent for cloud LLM processing.
    Future cloud requests will be blocked at pre-dispatch authorization.
    """
    from backend.app.ai.llm_consent import revoke_cloud_consent

    u_res = await db.execute(
        text("SELECT user_id FROM clinical.patients WHERE id = :pid"),
        {"pid": resolved_patient_id},
    )
    u_row = u_res.first()
    actor_id = u_row[0] if u_row else resolved_patient_id

    return await revoke_cloud_consent(
        patient_id=resolved_patient_id,
        provider=payload.provider,
        db=db,
        actor_user_id=actor_id,
        actor_role="PATIENT",
    )


@router.get("/me/consent/cloud", summary="Query active cloud LLM consent status")
async def get_patient_cloud_consent_status(
    provider: str = Query(default="gemini", description="Provider to check ('gemini')"),
    resolved_patient_id: UUID = Depends(get_current_patient_id),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Returns current active cloud LLM consent status for authenticated patient.
    """
    from backend.app.ai.llm_consent import get_patient_cloud_consent

    record = await get_patient_cloud_consent(
        patient_id=resolved_patient_id,
        provider=provider,
        db=db,
    )
    if not record:
        return {
            "patient_id": str(resolved_patient_id),
            "provider": provider,
            "status": "NOT_CONFIGURED",
            "is_active": False,
        }
    return record


class UploadDocumentRequest(BaseModel):
    document_name: str = Field(..., min_length=1, description="Original file name")
    document_type: str = Field(default="Prescription", description="Prescription, Lab Report, Discharge Summary, Clinical Record, Imaging, Other")
    file_format: str = Field(default="PDF", description="PDF, PNG, JPEG, JPG")
    file_size_bytes: Optional[int] = Field(default=None)
    data_base64: str = Field(..., min_length=1, description="Base64 encoded file content")
    notes: Optional[str] = Field(default=None)


@router.post("/me/documents", status_code=status.HTTP_201_CREATED, summary="Upload patient prescription or diagnostic report")
async def upload_patient_document(
    payload: UploadDocumentRequest,
    resolved_patient_id: UUID = Depends(get_current_patient_id),
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Saves an authenticated patient's uploaded prescription, diagnostic lab report, or discharge summary.
    Enforces maximum 10MB file limit, format whitelisting, and stores metadata in imaging.medical_images.
    """
    import base64
    import json
    from pathlib import Path
    from backend.app.config import settings

    allowed_formats = {"PDF", "PNG", "JPEG", "JPG"}
    fmt = (payload.file_format or "PDF").strip().upper()
    if fmt == "JPG":
        fmt = "JPEG"
    if fmt not in allowed_formats:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{fmt}'. Allowed formats are PDF, PNG, JPEG."
        )

    try:
        raw_bytes = base64.b64decode(payload.data_base64)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid base64 encoding for document payload."
        ) from exc

    MAX_BYTES = 10 * 1024 * 1024  # 10MB
    if len(raw_bytes) > MAX_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File size exceeds maximum allowed limit of 10MB."
        )

    doc_dir = Path(settings.IMAGE_UPLOADS_DIR) / "documents"
    doc_dir.mkdir(parents=True, exist_ok=True)

    doc_id = uuid4()
    ext = "pdf" if fmt == "PDF" else ("png" if fmt == "PNG" else "jpeg")
    saved_path = doc_dir / f"doc_{doc_id}.{ext}"

    with open(saved_path, "wb") as f:
        f.write(raw_bytes)

    doc_type = payload.document_type or "Prescription"
    modality = "PR" if "prescrip" in doc_type.lower() else "DOC"
    now = datetime.now(timezone.utc)

    meta = json.dumps({
        "original_filename": payload.document_name,
        "document_type": doc_type,
        "notes": payload.notes or "Uploaded via Patient Portal",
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
            "pid": resolved_patient_id,
            "itype": doc_type,
            "mod": modality,
            "uri": str(saved_path),
            "fmt": fmt,
            "sz": len(raw_bytes),
            "now": now,
            "uid": current_user.id,
            "meta": meta,
        }
    )
    await db.commit()

    return {
        "status": "success",
        "document_id": str(doc_id),
        "document_name": payload.document_name,
        "document_type": doc_type,
        "file_format": fmt,
        "file_size_bytes": len(raw_bytes),
        "uploaded_at": now.isoformat(),
    }


