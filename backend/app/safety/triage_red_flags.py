"""
backend/app/safety/triage_red_flags.py
Deterministic Pre/Post-LLM Triage Red-Flag Engine & Emergency Circuit Breaker.
Guarantees fail-closed clinical escalation for critical symptoms or vital sign collapse.
Zero LLM hallucination risk.
"""
from enum import Enum
from typing import List, Optional, Dict
from uuid import UUID
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from backend.app.safety.news2_rcp import News2Input, News2Result, calculate_news2


class UrgencyLevel(str, Enum):
    ROUTINE = "ROUTINE"
    SOON = "SOON"
    URGENT = "URGENT"
    EMERGENCY = "EMERGENCY"


# Canonical Critical Red-Flag Symptom Catalog & Multilingual / Hinglish Synonyms
RED_FLAG_SYMPTOM_LEXICON: Dict[str, List[str]] = {
    "chest_pain": [
        "chest_pain", "chest pain", "angina", "cardiac pain", "retrosternal pain",
        "pressure in chest", "chhati me dard", "chhati dard", "seene me dard", "seene me jalan"
    ],
    "breathlessness": [
        "breathlessness", "shortness of breath", "dyspnea", "gasping", "stridor", "choking",
        "difficulty breathing", "trouble breathing", "saans phulna", "saans lene me takleef", "dam phulna"
    ],
    "hemoptysis": [
        "hemoptysis", "coughing blood", "blood in sputum", "blood in cough", "khasi me khoon",
        "vomiting blood", "blood in vomit", "khoon ki ulti", "hematemesis", "vomit blood"
    ],
    "altered_sensorium": [
        "altered_sensorium", "altered sensorium", "confusion", "unconscious", "loss of consciousness",
        "behosh", "unresponsive", "delirium", "fainting", "syncope", "disoriented", "coma"
    ],
    "severe_bleeding": [
        "severe_bleeding", "severe bleeding", "hemorrhage", "profuse bleeding", "uncontrolled bleeding",
        "heavy bleeding", "khoon behna", "raktasrav", "bleeding profusely"
    ]
}


class TriageRedFlagsInput(BaseModel):
    patient_id: Optional[UUID] = None
    chat_session_id: Optional[UUID] = None
    symptoms: List[str] = Field(default_factory=list, description="Symptom codes or tags")
    raw_text: Optional[str] = Field(default=None, description="Free-text narrative from patient")
    vitals: Optional[News2Input] = None
    precomputed_news2: Optional[News2Result] = None
    llm_suggested_urgency: Optional[str] = None


class TriageRedFlagsResult(BaseModel):
    is_red_flag_triggered: bool
    urgency_level: UrgencyLevel
    triggered_rules: List[str]
    is_emergency_breaker_active: bool
    escalate_to_doctor: bool
    patient_emergency_banner: Optional[str] = None
    escalation_id: Optional[UUID] = None
    escalation_persisted: bool = False
    persistence_status: str = "NONE"
    persistence_error: Optional[str] = None


def check_symptom_red_flags(symptoms: List[str], raw_text: Optional[str] = None) -> List[str]:
    """
    Evaluates symptom codes and free-text strings against the critical red flag lexicon.
    Returns a list of triggered rule strings (e.g. ['RED_FLAG_SYMPTOM:chest_pain']).
    """
    triggered: List[str] = []
    norm_symptoms = [s.strip().lower() for s in symptoms if s]
    norm_text = (raw_text or "").lower()

    for canon_code, synonyms in RED_FLAG_SYMPTOM_LEXICON.items():
        matched = False
        # 1. Direct code match or substring match in symptoms list
        for s in norm_symptoms:
            if s == canon_code or any(syn in s for syn in synonyms):
                triggered.append(f"RED_FLAG_SYMPTOM:{canon_code}")
                matched = True
                break

        # 2. Free text search if not already matched
        if not matched and norm_text:
            if any(syn in norm_text for syn in synonyms):
                triggered.append(f"RED_FLAG_SYMPTOM:{canon_code}")

    return triggered


def check_vitals_red_flags(
    vitals: Optional[News2Input] = None,
    precomputed_news2: Optional[News2Result] = None
) -> List[str]:
    """
    Evaluates vitals against hard deterministic red flags:
    - NEWS2 >= 7
    - SpO2 < 92%
    - SBP < 90 mmHg
    """
    triggered: List[str] = []

    news2_res: Optional[News2Result] = precomputed_news2
    if news2_res is None and vitals is not None:
        news2_res = calculate_news2(vitals)

    if vitals is not None:
        if vitals.oxygen_saturation < 92.0:
            triggered.append(f"RED_FLAG_VITAL:SpO2={vitals.oxygen_saturation:.1f}%_BELOW_92")
        if vitals.systolic_bp < 90:
            triggered.append(f"RED_FLAG_VITAL:SBP={vitals.systolic_bp}mmHg_BELOW_90")

    if news2_res is not None and news2_res.total_score >= 7:
        triggered.append(f"RED_FLAG_VITAL:NEWS2={news2_res.total_score}_HIGH_RISK")

    return triggered


def evaluate_triage_red_flags(input_data: TriageRedFlagsInput) -> TriageRedFlagsResult:
    """
    Deterministic evaluation of critical red flags across symptoms and vitals.
    Forces urgency_level='EMERGENCY' and activates circuit breaker if any trigger fires.
    """
    symptom_triggers = check_symptom_red_flags(input_data.symptoms, input_data.raw_text)
    vitals_triggers = check_vitals_red_flags(input_data.vitals, input_data.precomputed_news2)

    all_triggers = symptom_triggers + vitals_triggers
    is_triggered = len(all_triggers) > 0

    if is_triggered:
        urgency = UrgencyLevel.EMERGENCY
        circuit_breaker = True
        escalate_doc = True
        banner = (
            "EMERGENCY ALERT: One or more critical clinical red flags detected. "
            "Regular outpatient booking is disabled. Please report immediately to Casualty / "
            "Emergency Department or call 108 for emergency ambulance support."
        )
    else:
        # Fall back to LLM suggested urgency or ROUTINE
        if input_data.llm_suggested_urgency:
            try:
                urgency = UrgencyLevel(input_data.llm_suggested_urgency.upper())
            except ValueError:
                urgency = UrgencyLevel.ROUTINE
        else:
            urgency = UrgencyLevel.ROUTINE
        circuit_breaker = False
        escalate_doc = (urgency in {UrgencyLevel.URGENT, UrgencyLevel.EMERGENCY})
        banner = None

    return TriageRedFlagsResult(
        is_red_flag_triggered=is_triggered,
        urgency_level=urgency,
        triggered_rules=all_triggers,
        is_emergency_breaker_active=circuit_breaker,
        escalate_to_doctor=escalate_doc,
        patient_emergency_banner=banner,
        escalation_id=None
    )


async def evaluate_and_persist_triage_red_flags(
    input_data: TriageRedFlagsInput,
    db: Optional[AsyncSession] = None
) -> TriageRedFlagsResult:
    """
    Evaluates red flags and, if EMERGENCY, durably and idempotently persists an
    unacknowledged row into clinical.triage_escalations inside the database transaction.
    Guarantees fail-closed safety and explicit persistence failure reporting (CLIN-001).
    """
    res = evaluate_triage_red_flags(input_data)

    if res.is_red_flag_triggered and input_data.patient_id is not None:
        from backend.app.safety.emergency_escalation import persist_emergency_escalation

        rule_desc = "; ".join(res.triggered_rules)
        persisted, esc_id, life_status, err_msg = await persist_emergency_escalation(
            patient_id=input_data.patient_id,
            triggered_by_rule=rule_desc,
            db=db,
            chat_session_id=input_data.chat_session_id,
        )

        res.escalation_persisted = persisted
        res.escalation_id = esc_id
        res.persistence_status = life_status
        res.persistence_error = err_msg

        if not persisted:
            res.patient_emergency_banner = (
                "🚨 CRITICAL CLINICAL SAFETY ALERT: Severe emergency symptoms detected. "
                "System alert persistence failed, but emergency protocols are active. "
                "Routine appointment booking is locked. Please proceed immediately to Emergency Casualty or call 108 for an ambulance."
            )

    return res

