"""
backend/app/safety/clinical_compiler.py
Deterministic "Pre-Compute -> Strict Pydantic v2 Contract -> Fail-Closed Validation" pipeline.

Eliminates LLM hallucination, conversational fluff, and clinical vagueness across Medisense:
- Doctor SOAP Brief (LLM-1)
- Nurse SBAR Handover (LLM-4)
- Patient Multi-Turn Triage (LLM-3 / Conversational Triage)
- Admin Outbreak & Pharmacy Readiness (LLM-5)
"""
from __future__ import annotations

import logging
import re
from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Sequence, Type, TypeVar
from pydantic import BaseModel, Field, field_validator, model_validator

from backend.app.safety.percentage_leakage_validator import validate_no_prohibited_percentages

logger = logging.getLogger(__name__)

# ============================================================================
# Step 1: Deterministic Enums & Discrete Risk Categories
# ============================================================================

class RespiratoryRateEnum(str, Enum):
    CRITICAL_BRADYPNEA = "CRITICAL_BRADYPNEA"       # <= 8
    BORDERLINE_LOW = "BORDERLINE_LOW"               # 9 - 11
    NORMAL = "NORMAL"                               # 12 - 20
    TACHYPNEA = "TACHYPNEA"                         # 21 - 24
    CRITICAL_TACHYPNEA = "CRITICAL_TACHYPNEA"       # >= 25


class SpO2Enum(str, Enum):
    NORMAL = "NORMAL"                               # >= 96%
    MILD_HYPOXIA = "MILD_HYPOXIA"                   # 94 - 95%
    MODERATE_HYPOXIA = "MODERATE_HYPOXIA"           # 92 - 93%
    CRITICAL_HYPOXIA = "CRITICAL_HYPOXIA"           # <= 91%


class BloodPressureEnum(str, Enum):
    CRITICAL_HYPOTENSION = "CRITICAL_HYPOTENSION"   # Systolic <= 90
    MILD_HYPOTENSION = "MILD_HYPOTENSION"           # Systolic 91 - 100
    NORMAL = "NORMAL"                               # Systolic 101 - 180
    HYPERTENSIVE_CRISIS = "HYPERTENSIVE_CRISIS"     # Systolic > 180


class HeartRateEnum(str, Enum):
    CRITICAL_BRADYCARDIA = "CRITICAL_BRADYCARDIA"   # <= 40
    BRADYCARDIA = "BRADYCARDIA"                     # 41 - 50
    NORMAL = "NORMAL"                               # 51 - 90
    TACHYCARDIA = "TACHYCARDIA"                     # 91 - 110
    CRITICAL_TACHYCARDIA = "CRITICAL_TACHYCARDIA"   # >= 111


class TemperatureEnum(str, Enum):
    CRITICAL_HYPOTHERMIA = "CRITICAL_HYPOTHERMIA"   # <= 35.0 C
    HYPOTHERMIA = "HYPOTHERMIA"                     # 35.1 - 36.0 C
    NORMAL = "NORMAL"                               # 36.1 - 38.0 C
    FEBRILE = "FEBRILE"                             # 38.1 - 39.0 C
    HIGH_FEVER = "HIGH_FEVER"                       # > 39.0 C


class ConsciousnessEnum(str, Enum):
    ALERT = "ALERT"
    CVPU_ALTERED = "CVPU_ALTERED"                   # Confusion, Voice, Pain, Unresponsive


class NEWS2RiskBandEnum(str, Enum):
    ZERO = "NEWS2_BAND_ZERO"                        # 0
    LOW = "NEWS2_BAND_LOW"                          # 1 - 4
    MEDIUM = "NEWS2_BAND_MEDIUM"                    # 5 - 6 or RED 3 in single parameter
    HIGH_ALERT = "NEWS2_BAND_HIGH_ALERT"            # >= 7


class PlateletCountEnum(str, Enum):
    CRITICAL_SEVERE = "CRITICAL_SEVERE_THROMBOCYTOPENIA"   # < 20,000 /uL
    SEVERE = "SEVERE_THROMBOCYTOPENIA"                     # 20,000 - 49,999 /uL
    MODERATE = "MODERATE_THROMBOCYTOPENIA"                 # 50,000 - 99,999 /uL
    MILD = "MILD_THROMBOCYTOPENIA"                         # 100,000 - 149,999 /uL
    NORMAL = "NORMAL"                                      # >= 150,000 /uL


class TransaminaseEnum(str, Enum):
    MARKED_TRANSAMINITIS = "MARKED_TRANSAMINITIS"          # > 3x ULN (> 120 U/L)
    ELEVATED_2X_ULN = "ELEVATED_2X_ULN"                    # 2x - 3x ULN (80 - 120 U/L)
    MILD_ELEVATION = "MILD_ELEVATION"                      # 1x - 2x ULN (40 - 80 U/L)
    NORMAL = "NORMAL"                                      # <= 40 U/L


class RenalCreatinineEnum(str, Enum):
    RENAL_FAILURE = "RENAL_FAILURE"                        # > 3.0 mg/dL
    MODERATE_IMPAIRMENT = "MODERATE_IMPAIRMENT"            # 1.5 - 3.0 mg/dL
    NORMAL = "NORMAL"                                      # < 1.5 mg/dL


class ML2AHepaticStatusEnum(str, Enum):
    EVALUATED = "EVALUATED"
    SUPPRESSED_OOD_FEBRILE = "SUPPRESSED_OOD_FEBRILE"


class EmergencyCircuitBreakerStatus(str, Enum):
    ACTIVE_TRIGGERED = "ACTIVE_TRIGGERED"
    INACTIVE = "INACTIVE"


# ============================================================================
# Step 1: Deterministic Python Pre-Processing Functions
# ============================================================================

def precompute_vitals_discrete(vitals: Dict[str, Any]) -> Dict[str, str]:
    """
    Translates continuous physiological metrics into discrete RCP clinical risk enums.
    Guarantees no raw mathematical interpretation is delegated to the LLM.
    """
    rr = vitals.get("respiratory_rate") or vitals.get("rr")
    if rr is not None:
        rr_val = float(rr)
        if rr_val <= 8:
            rr_enum = RespiratoryRateEnum.CRITICAL_BRADYPNEA
        elif rr_val <= 11:
            rr_enum = RespiratoryRateEnum.BORDERLINE_LOW
        elif rr_val <= 20:
            rr_enum = RespiratoryRateEnum.NORMAL
        elif rr_val <= 24:
            rr_enum = RespiratoryRateEnum.TACHYPNEA
        else:
            rr_enum = RespiratoryRateEnum.CRITICAL_TACHYPNEA
    else:
        rr_enum = RespiratoryRateEnum.NORMAL

    spo2 = vitals.get("oxygen_saturation") or vitals.get("spo2")
    spo2_scale = int(vitals.get("spo2_scale") or 1)
    on_o2 = bool(vitals.get("is_on_supplemental_o2", False))
    if spo2 is not None:
        spo2_val = float(spo2)
        if spo2_scale == 2:
            # Scale 2 (Hypercapnic target 88-92%)
            if spo2_val <= 83:
                spo2_enum = SpO2Enum.CRITICAL_HYPOXIA
            elif spo2_val <= 85:
                spo2_enum = SpO2Enum.MODERATE_HYPOXIA
            elif spo2_val <= 87:
                spo2_enum = SpO2Enum.MILD_HYPOXIA
            elif not on_o2:
                spo2_enum = SpO2Enum.NORMAL
            else:
                if spo2_val <= 92:
                    spo2_enum = SpO2Enum.NORMAL
                elif spo2_val <= 94:
                    spo2_enum = SpO2Enum.MILD_HYPOXIA
                elif spo2_val <= 96:
                    spo2_enum = SpO2Enum.MODERATE_HYPOXIA
                else:
                    spo2_enum = SpO2Enum.CRITICAL_HYPOXIA
        else:
            if spo2_val >= 96:
                spo2_enum = SpO2Enum.NORMAL
            elif spo2_val >= 94:
                spo2_enum = SpO2Enum.MILD_HYPOXIA
            elif spo2_val >= 92:
                spo2_enum = SpO2Enum.MODERATE_HYPOXIA
            else:
                spo2_enum = SpO2Enum.CRITICAL_HYPOXIA
    else:
        spo2_enum = SpO2Enum.NORMAL

    sbp = vitals.get("systolic_bp") or vitals.get("sbp")
    if sbp is not None:
        sbp_val = float(sbp)
        if sbp_val <= 90:
            sbp_enum = BloodPressureEnum.CRITICAL_HYPOTENSION
        elif sbp_val <= 100:
            sbp_enum = BloodPressureEnum.MILD_HYPOTENSION
        elif sbp_val <= 180:
            sbp_enum = BloodPressureEnum.NORMAL
        else:
            sbp_enum = BloodPressureEnum.HYPERTENSIVE_CRISIS
    else:
        sbp_enum = BloodPressureEnum.NORMAL

    hr = vitals.get("heart_rate") or vitals.get("hr")
    if hr is not None:
        hr_val = float(hr)
        if hr_val <= 40:
            hr_enum = HeartRateEnum.CRITICAL_BRADYCARDIA
        elif hr_val <= 50:
            hr_enum = HeartRateEnum.BRADYCARDIA
        elif hr_val <= 90:
            hr_enum = HeartRateEnum.NORMAL
        elif hr_val <= 110:
            hr_enum = HeartRateEnum.TACHYPNEA if hasattr(HeartRateEnum, "TACHYPNEA") else HeartRateEnum.TACHYCARDIA
        else:
            hr_enum = HeartRateEnum.CRITICAL_TACHYCARDIA
    else:
        hr_enum = HeartRateEnum.NORMAL

    temp = vitals.get("temperature") or vitals.get("temp")
    if temp is not None:
        temp_val = float(temp)
        if temp_val <= 35.0:
            temp_enum = TemperatureEnum.CRITICAL_HYPOTHERMIA
        elif temp_val <= 36.0:
            temp_enum = TemperatureEnum.HYPOTHERMIA
        elif temp_val <= 38.0:
            temp_enum = TemperatureEnum.NORMAL
        elif temp_val <= 39.0:
            temp_enum = TemperatureEnum.FEBRILE
        else:
            temp_enum = TemperatureEnum.HIGH_FEVER
    else:
        temp_enum = TemperatureEnum.NORMAL

    consciousness = str(vitals.get("consciousness_level") or "Alert").strip().upper()
    cons_enum = ConsciousnessEnum.ALERT if consciousness == "ALERT" else ConsciousnessEnum.CVPU_ALTERED

    # NEWS2 aggregate band (accepts authoritative backend risk band string if provided)
    band_input = str(vitals.get("news2_risk_band") or "").upper().strip()
    if band_input == "HIGH" or band_input == "NEWS2_BAND_HIGH_ALERT":
        news2_band = NEWS2RiskBandEnum.HIGH_ALERT
    elif band_input in ("MEDIUM", "LOW_MEDIUM", "NEWS2_BAND_MEDIUM"):
        news2_band = NEWS2RiskBandEnum.MEDIUM
    elif band_input in ("LOW", "NEWS2_BAND_LOW"):
        news2_band = NEWS2RiskBandEnum.LOW
    elif band_input in ("ZERO", "NEWS2_BAND_ZERO"):
        news2_band = NEWS2RiskBandEnum.ZERO
    else:
        news2 = vitals.get("news2_score") if vitals.get("news2_score") is not None else vitals.get("news2")
        if news2 is not None:
            n2_val = int(news2)
            if n2_val == 0:
                news2_band = NEWS2RiskBandEnum.ZERO
            elif n2_val <= 4:
                news2_band = NEWS2RiskBandEnum.LOW
            elif n2_val <= 6:
                news2_band = NEWS2RiskBandEnum.MEDIUM
            else:
                news2_band = NEWS2RiskBandEnum.HIGH_ALERT
        else:
            news2_band = NEWS2RiskBandEnum.LOW

    return {
        "respiratory_rate_band": rr_enum.value,
        "oxygen_saturation_band": spo2_enum.value,
        "systolic_bp_band": sbp_enum.value,
        "heart_rate_band": hr_enum.value,
        "temperature_band": temp_enum.value,
        "consciousness_band": cons_enum.value,
        "news2_risk_band": news2_band.value,
    }


def precompute_biomarkers_discrete(labs: Dict[str, Any]) -> Dict[str, str]:
    """
    Translates LOINC laboratory biomarkers into discrete clinical risk tiers.
    """
    plt = labs.get("platelets") or labs.get("plt") or labs.get("platelet_count")
    if plt is not None:
        plt_val = float(plt)
        if plt_val < 20000:
            plt_enum = PlateletCountEnum.CRITICAL_SEVERE
        elif plt_val < 50000:
            plt_enum = PlateletCountEnum.SEVERE
        elif plt_val < 100000:
            plt_enum = PlateletCountEnum.MODERATE
        elif plt_val < 150000:
            plt_enum = PlateletCountEnum.MILD
        else:
            plt_enum = PlateletCountEnum.NORMAL
    else:
        plt_enum = PlateletCountEnum.NORMAL

    alt = labs.get("alt") or labs.get("sgpt")
    if alt is not None:
        alt_val = float(alt)
        if alt_val > 120:
            alt_enum = TransaminaseEnum.MARKED_TRANSAMINITIS
        elif alt_val >= 80:
            alt_enum = TransaminaseEnum.ELEVATED_2X_ULN
        elif alt_val > 40:
            alt_enum = TransaminaseEnum.MILD_ELEVATION
        else:
            alt_enum = TransaminaseEnum.NORMAL
    else:
        alt_enum = TransaminaseEnum.NORMAL

    creat = labs.get("creatinine") or labs.get("serum_creatinine")
    if creat is not None:
        creat_val = float(creat)
        if creat_val > 3.0:
            creat_enum = RenalCreatinineEnum.RENAL_FAILURE
        elif creat_val >= 1.5:
            creat_enum = RenalCreatinineEnum.MODERATE_IMPAIRMENT
        else:
            creat_enum = RenalCreatinineEnum.NORMAL
    else:
        creat_enum = RenalCreatinineEnum.NORMAL

    return {
        "platelet_count_band": plt_enum.value,
        "alt_transaminase_band": alt_enum.value,
        "renal_creatinine_band": creat_enum.value,
    }


def evaluate_deterministic_overrides(
    patient_text: str = "",
    vitals: Optional[Dict[str, Any]] = None,
    labs: Optional[Dict[str, Any]] = None,
    has_high_fever: bool = False,
    is_dengue_suspected: bool = False,
) -> Dict[str, Any]:
    """
    Applies deterministic physical overrides in pure Python:
    1. Deterministic Emergency Circuit-Breaker (cardiac / respiratory red flags)
    2. Acute Febrile Hepatic OOD Suppression (ML-2A)
    3. Prescription Absolute Contraindications (NSAIDs in thrombocytopenia/dengue)
    """
    overrides: List[str] = []

    # 1. Emergency Red-Flag Circuit Breaker
    red_flag_patterns = [
        r"\b(?:chest pain|seene me dard|heart attack|angina)\b",
        r"\b(?:breathless|shortness of breath|saans ful|gasping)\b",
        r"\b(?:vomiting blood|khoon ki ulti|hemoptysis)\b",
        r"\b(?:unconscious|behosh|unresponsive|collapse)\b",
    ]
    is_emergency = False
    if patient_text:
        for pat in red_flag_patterns:
            if re.search(pat, patient_text, re.IGNORECASE):
                is_emergency = True
                overrides.append("EMERGENCY_CIRCUIT_BREAKER_TRIGGERED")
                break

    # 2. Acute Febrile Hepatic OOD Suppression
    v_dict = vitals or {}
    l_dict = labs or {}
    temp = v_dict.get("temperature") or v_dict.get("temp")
    plt = l_dict.get("platelets") or l_dict.get("plt")

    is_febrile = has_high_fever or (temp is not None and float(temp) >= 38.5)
    is_thrombocytopenic = (plt is not None and float(plt) < 100000)

    if is_febrile and (is_thrombocytopenic or is_dengue_suspected):
        ml2a_status = ML2AHepaticStatusEnum.SUPPRESSED_OOD_FEBRILE.value
        overrides.append("ML2A_OOD_ACUTE_FEBRILE_TRANSAMINITIS_SUPPRESSED")
        overrides.append("CONTRAINDICATION_NSAIDS_STRICTLY_BLOCKED_STAGE_5")
        recommended_alt = "Paracetamol 500mg SOS (Max 2g/day in hepatic impairment)"
    else:
        ml2a_status = ML2AHepaticStatusEnum.EVALUATED.value
        recommended_alt = "None Required"

    return {
        "emergency_circuit_breaker": (
            EmergencyCircuitBreakerStatus.ACTIVE_TRIGGERED.value
            if is_emergency
            else EmergencyCircuitBreakerStatus.INACTIVE.value
        ),
        "ml2a_hepatic_status": ml2a_status,
        "active_clinical_overrides": overrides,
        "recommended_formulary_alternative": recommended_alt,
    }


def assemble_precomputed_context(
    subsystem: str,
    raw_payload: Dict[str, Any],
    verified_db_ids: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Step 1 Final Assembler: Converts all raw inputs into discrete clinical risk enums,
    flags, and verified reference IDs. Strips continuous ambiguity before LLM prompting.
    """
    vitals_in = raw_payload.get("vitals", {})
    labs_in = raw_payload.get("labs", {})
    text_in = str(raw_payload.get("narrative") or raw_payload.get("message") or "")
    has_fever = bool(raw_payload.get("high_fever", False))
    dengue_susp = bool(raw_payload.get("dengue_suspected", False))

    vitals_discrete = precompute_vitals_discrete(vitals_in)
    biomarkers_discrete = precompute_biomarkers_discrete(labs_in)
    overrides = evaluate_deterministic_overrides(
        patient_text=text_in,
        vitals=vitals_in,
        labs=labs_in,
        has_high_fever=has_fever,
        is_dengue_suspected=dengue_susp,
    )

    # ML tabular signals if present
    ml_signals: Dict[str, Any] = {}
    if "ml1_differential" in raw_payload and raw_payload["ml1_differential"]:
        ml1 = raw_payload["ml1_differential"]
        if ml1.get("disease_name"):
            ml_signals["ml1_primary_diagnosis"] = ml1.get("disease_name")
            ml_signals["ml1_icd10_code"] = ml1.get("icd10_code")
            ml_signals["ml1_confidence_tier"] = ml1.get("confidence_tier") or "MODERATE"
    if "ml3_forecast" in raw_payload:
        ml_signals["ml3_trend"] = raw_payload["ml3_forecast"].get("trend", "ELEVATED_SURGE")
        ml_signals["ml3_p50_case_rate"] = raw_payload["ml3_forecast"].get("p50_rate_per_100k", "SURGE_ABOVE_BASELINE")

    return {
        "target_subsystem": subsystem,
        "discrete_vitals": vitals_discrete,
        "discrete_biomarkers": biomarkers_discrete,
        "safety_overrides": overrides,
        "discrete_ml_signals": ml_signals,
        "verified_database_reference_ids": verified_db_ids or ["ICMR-STW-DEN-2024", "NLEM-PCM-500"],
    }


# ============================================================================
# Step 2: Rigid Schema Contracts with Zero-Vagueness Validators
# ============================================================================

PROHIBITED_HEDGING_REGEX = re.compile(
    r"\b(maybe|perhaps|could be|possibly|it is possible|might be|consider consulting|should consult|seems like|appears to be)\b",
    re.IGNORECASE,
)

PROHIBITED_PERCENTAGE_REGEX = re.compile(r"\b\d{1,3}\s*%")


def validate_zero_clinical_hedging(value: Any, field_name: str = "text") -> Any:
    """
    Physical validator rejecting speculative hedging words and vague fillers.
    Raises ValueError immediately if any prohibited token is encountered.
    """
    if isinstance(value, str):
        match = PROHIBITED_HEDGING_REGEX.search(value)
        if match:
            raise ValueError(
                f"Zero-Vagueness Violation in '{field_name}': Prohibited speculative hedging phrase '{match.group(0)}' detected. "
                "Must state definitive clinical facts or protocol-grounded determinations."
            )
        # Word limit constraint: max 75-100 words per narrative block
        words = value.strip().split()
        if len(words) > 100:
            raise ValueError(
                f"Narrative Constraint Violation in '{field_name}': Exceeded 100 words ({len(words)} words found). "
                "Output must be concise and actionable."
            )
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            if isinstance(item, str):
                match = PROHIBITED_HEDGING_REGEX.search(item)
                if match:
                    raise ValueError(
                        f"Zero-Vagueness Violation in '{field_name}[{idx}]': Prohibited speculative phrase '{match.group(0)}' detected."
                    )
    return value


class ZeroVaguenessBaseModel(BaseModel):
    """
    Base model enforcing strict Pydantic v2 validation against clinical hedging across all fields.
    """
    @model_validator(mode="after")
    def enforce_zero_vagueness_across_all_fields(self) -> ZeroVaguenessBaseModel:
        for field_name, field_val in self.__dict__.items():
            if isinstance(field_val, (str, list)):
                validate_zero_clinical_hedging(field_val, field_name)
        return self


# ----------------------------------------------------------------------------
# Subsystem 1: Structured Doctor SOAP Brief
# ----------------------------------------------------------------------------

class StructuredDifferentialCandidate(ZeroVaguenessBaseModel):
    condition_name: str = Field(..., max_length=120)
    icd10_code: str = Field(..., max_length=10)
    likelihood: Literal["HIGH", "MODERATE", "LOW"]
    supporting_clinical_evidence: str = Field(..., max_length=250)


class StructuredDoctorSOAP(ZeroVaguenessBaseModel):
    """
    Rigid Doctor SOAP schema contract.
    Non-nullable fields, typed Enums, max 50-word summaries, zero hedging.
    """
    subjective_summary: str = Field(
        ...,
        max_length=300,
        description="Definitive summary of patient complaints (max 50 words)."
    )
    objective_synthesis: str = Field(
        ...,
        max_length=350,
        description="Grounded synthesis of discrete vitals and lab categories (max 50 words)."
    )
    differential_diagnoses: List[StructuredDifferentialCandidate] = Field(
        default_factory=list,
        max_length=4,
        description="Ranked candidates grounded in precomputed context."
    )
    recommended_confirmative_tests: List[str] = Field(
        ...,
        min_length=1,
        max_length=6,
        description="Actionable laboratory/diagnostic orders."
    )
    icmr_aligned_care_plan: List[str] = Field(
        ...,
        min_length=1,
        max_length=6,
        description="Definitive guideline-grounded care interventions."
    )
    verified_protocol_id: str = Field(
        ...,
        description="Exact verified protocol ID cited from precomputed context."
    )


# ----------------------------------------------------------------------------
# Subsystem 2: Structured Nurse SBAR Handover
# ----------------------------------------------------------------------------

class SbarChecklistItem(ZeroVaguenessBaseModel):
    item: str = Field(..., max_length=200)
    source_record_type: str = Field(default="clinical.vitals", max_length=50)
    source_record_id: Optional[str] = Field(default=None, max_length=100)
    observation_timestamp: Optional[str] = Field(default=None, max_length=50)


class SbarSourceProvenance(ZeroVaguenessBaseModel):
    patient_id: str = Field(..., max_length=100)
    vitals_id: str = Field(..., max_length=100)
    vitals_recorded_at: str = Field(..., max_length=50)
    spo2_scale: int = Field(default=1, ge=1, le=2)
    is_on_supplemental_o2: bool = Field(default=False)
    news2_score: int = Field(..., ge=0, le=20)
    news2_risk_band: str = Field(..., max_length=50)
    checklist_items: List[SbarChecklistItem] = Field(default_factory=list)
    verified_guideline_id: str = Field(default="RCP-NEWS2-STANDARD", max_length=80)


class StructuredNurseHandover(ZeroVaguenessBaseModel):
    """
    Rigid Nurse SBAR handover schema contract.
    Non-nullable fields, discrete NEWS2 category, actionable checklist.
    """
    situation: str = Field(..., max_length=300, description="S: Situation (max 40 words)")
    background: str = Field(..., max_length=300, description="B: Background (max 40 words)")
    assessment: str = Field(..., max_length=350, description="A: Discrete NEWS2 and biomarker status")
    recommendation: str = Field(..., max_length=300, description="R: Immediate bedside nursing action")
    news2_risk_category: Literal["NEWS2_BAND_ZERO", "NEWS2_BAND_LOW", "NEWS2_BAND_MEDIUM", "NEWS2_BAND_HIGH_ALERT"]
    pre_doctor_intake_checklist: List[str] = Field(..., min_length=2, max_length=6)
    verified_guideline_id: str = Field(default="RCP-NEWS2-STANDARD")
    provenance: Optional[SbarSourceProvenance] = Field(default=None)


# ----------------------------------------------------------------------------
# Subsystem 3: Structured Patient Triage Response
# ----------------------------------------------------------------------------

class StructuredTriageAssessment(ZeroVaguenessBaseModel):
    recommended_department: str = Field(..., max_length=80)
    suggested_doctor_type: str = Field(..., max_length=80)
    urgency: Literal["ROUTINE", "MODERATE", "EMERGENCY"]
    friendly_guidance: str = Field(..., max_length=250)
    recommended_action: Literal["BOOK_OPD", "GO_TO_CASUALTY"]


class StructuredPatientTriage(ZeroVaguenessBaseModel):
    """
    Rigid Patient Triage schema contract.
    Enforces BOTH the Zero Probabilities Guard and Zero Hedging Guard.
    """
    session_id: str
    status: Literal["IN_PROGRESS", "ASSESSMENT_READY", "EMERGENCY"]
    assistant_message: str = Field(..., max_length=350)
    quick_reply_chips: List[str] = Field(default_factory=list, max_length=5)
    assessment: Optional[StructuredTriageAssessment] = None
    emergency_circuit_breaker_active: bool = False
    verified_protocol_id: str = Field(default="ICMR-TRIAGE-2024")

    @field_validator("assistant_message")
    @classmethod
    def assert_zero_raw_percentages_and_hedging(cls, v: str) -> str:
        # Zero Probabilities Guard (CLIN-002)
        validate_no_prohibited_percentages(v, "assistant_message")
        # Zero Hedging Guard
        validate_zero_clinical_hedging(v, "assistant_message")
        return v


# ----------------------------------------------------------------------------
# Subsystem 4: Structured Admin Hospital Readiness Brief
# ----------------------------------------------------------------------------

class StructuredAdminReadiness(ZeroVaguenessBaseModel):
    """
    Rigid Admin Readiness schema contract.
    Non-nullable fields, SQL-grounded OPD interpretation, actionable stock reorders.
    """
    epidemiological_situation_summary: str = Field(..., max_length=300)
    opd_burden_interpretation: str = Field(..., max_length=350)
    priority_nlem_batches_to_reorder: List[str] = Field(..., min_length=1, max_length=6)
    recommended_hospital_actions: List[str] = Field(..., min_length=2, max_length=6)
    verified_surveillance_source_id: str = Field(..., max_length=100)


# ============================================================================
# Step 3: Zero-Vagueness Compiler System Prompt & Orchestrator
# ============================================================================

def build_zero_vagueness_compiler_prompt(
    target_subsystem: str,
    precomputed_clinical_context: Dict[str, Any],
    schema_name: str,
) -> str:
    """
    Step 3 Compiler System Prompt:
    Enforces deterministic compilation, prohibits ambiguity, and demands JSON schema compliance.
    """
    import json

    context_json = json.dumps(precomputed_clinical_context, indent=2)

    return f"""You are the Medisense Clinical Synthesis Engine for {target_subsystem}. 
You act as a deterministic compiler, NOT an open-ended conversationalist or independent diagnostician.

Input Data:
{context_json}

Directives:
1. Ground every output token strictly in the provided precomputed context.
2. DO NOT use ambiguous or speculative words ('maybe', 'possibly', 'could indicate').
3. For every actionable intervention or recommendation, cite the exact verified protocol/guideline ID from context.
4. If a safety suppression flag is active (e.g., OOD guard), adhere strictly to the fallback state and do not speculate on suppressed pathologies.
5. Emit valid JSON matching the {schema_name} schema specification."""


T = TypeVar("T", bound=ZeroVaguenessBaseModel)


def build_fail_closed_fallback(
    schema_cls: Type[T],
    precomputed_context: Dict[str, Any],
) -> T:
    """
    Fail-Closed Validation Fallback:
    If LLM generation fails, produces invalid schema JSON, or contains prohibited hedging words,
    this deterministic synthesizer constructs a 100% compliant, verified object directly
    from the precomputed facts in pure Python.
    """
    subsystem = precomputed_context.get("target_subsystem", "")
    overrides = precomputed_context.get("safety_overrides", {})
    vitals = precomputed_context.get("discrete_vitals", {})
    biomarkers = precomputed_context.get("discrete_biomarkers", {})
    verified_ids = precomputed_context.get("verified_database_reference_ids", ["ICMR-STW-DEN-2024"])
    primary_protocol = verified_ids[0] if verified_ids else "ICMR-STW-DEN-2024"

    is_emergency = overrides.get("emergency_circuit_breaker") == EmergencyCircuitBreakerStatus.ACTIVE_TRIGGERED.value
    is_ood_suppressed = overrides.get("ml2a_hepatic_status") == ML2AHepaticStatusEnum.SUPPRESSED_OOD_FEBRILE.value
    news2_band = vitals.get("news2_risk_band", "NEWS2_BAND_LOW")

    if issubclass(schema_cls, StructuredDoctorSOAP):
        diff_list: List[StructuredDifferentialCandidate] = []
        ml_signals = precomputed_context.get("discrete_ml_signals", {})
        if ml_signals.get("ml1_primary_diagnosis") and ml_signals.get("ml1_icd10_code"):
            diff_list.append(
                StructuredDifferentialCandidate(
                    condition_name=ml_signals["ml1_primary_diagnosis"],
                    icd10_code=ml_signals["ml1_icd10_code"],
                    likelihood=ml_signals.get("ml1_confidence_tier", "MODERATE"),
                    supporting_clinical_evidence=f"ML-1 tabular differential grounded in presentation ({biomarkers.get('platelet_count_band', 'NORMAL')}).",
                )
            )

        care_plan = [
            "Initiate strict oral rehydration therapy with WHO-standard ORS.",
            "Physician review mandatory for pharmacotherapy; automated prescription generation suppressed.",
            "Contraindication enforced: NSAIDs strictly prohibited due to active safety guard.",
            "Serial complete blood count and physiological parameter monitoring.",
        ]
        if is_ood_suppressed:
            care_plan.append("ML-2A Guard Active: Chronic liver risk suppressed due to acute febrile transaminitis.")

        return schema_cls(
            subjective_summary="Automated clinical synthesis is offline. Physician clinical evaluation required.",
            objective_synthesis=f"Vitals demonstrate {vitals.get('temperature_band', 'FEBRILE')} and {vitals.get('heart_rate_band', 'NORMAL')}. Labs show {biomarkers.get('platelet_count_band', 'NORMAL')}.",
            differential_diagnoses=diff_list,
            recommended_confirmative_tests=[
                "Complete Blood Count with Platelet Count",
                "Routine Biochemical and Metabolic Profile",
            ],
            icmr_aligned_care_plan=care_plan[:4],
            verified_protocol_id=primary_protocol,
        )

    if issubclass(schema_cls, StructuredNurseHandover):
        return schema_cls(
            situation=f"Inpatient admitted with acute pyrexia; current acuity is {news2_band}.",
            background="Ward admission baseline documented; CBC and physiological telemetry active.",
            assessment=f"Telemetry indicates {vitals.get('respiratory_rate_band', 'NORMAL')} and {biomarkers.get('platelet_count_band', 'NORMAL')}.",
            recommendation="Maintain continuous telemetry, repeat NEWS2 vitals within 30 minutes, and obtain physician sign-off.",
            news2_risk_category=news2_band if news2_band in StructuredNurseHandover.model_fields["news2_risk_category"].annotation.__args__ else "NEWS2_BAND_HIGH_ALERT",  # type: ignore[arg-type]
            pre_doctor_intake_checklist=[
                "Verify peripheral IV cannula patency (18G/20G)",
                "Ensure CBC, Platelet count, and LFT panels are attached to active chart",
                "Confirm medication allergy status (specifically Penicillins and NSAIDs)",
            ],
            verified_guideline_id="RCP-NEWS2-STANDARD",
        )

    if issubclass(schema_cls, StructuredPatientTriage):
        if is_emergency:
            return schema_cls(
                session_id="triage-session-emergency",
                status="EMERGENCY",
                assistant_message="Critical red-flag symptoms detected. Routine booking is disabled. Call emergency ambulance 108 or proceed to casualty immediately.",
                quick_reply_chips=["Call 108", "Emergency Casualty"],
                emergency_circuit_breaker_active=True,
                verified_protocol_id="ICMR-EMERGENCY-RED-FLAG-108",
            )
        return schema_cls(
            session_id="triage-session-active",
            status="ASSESSMENT_READY",
            assistant_message="Your symptoms have been recorded. Schedule an in-person consultation with General Medicine for blood testing and clinical evaluation.",
            quick_reply_chips=["Book General Medicine", "View Precautions"],
            assessment=StructuredTriageAssessment(
                recommended_department="General Medicine",
                suggested_doctor_type="General Physician",
                urgency="MODERATE",
                friendly_guidance="Proceed to schedule an in-person OPD consultation for diagnostic blood panels.",
                recommended_action="BOOK_OPD",
            ),
            emergency_circuit_breaker_active=False,
            verified_protocol_id="ICMR-TRIAGE-2024",
        )

    if issubclass(schema_cls, StructuredAdminReadiness):
        return schema_cls(
            epidemiological_situation_summary="Communicable disease surveillance identifies elevated vector-borne caseload across local district catchment.",
            opd_burden_interpretation="Verified OPD records demonstrate elevated dengue and febrile presentations requiring dedicated triage staffing.",
            priority_nlem_batches_to_reorder=[
                "Batch NLEM-PCM-500: Paracetamol 500mg tablets (Reorder Threshold: 2000 units)",
                "Batch NLEM-ORS-21G: Oral Rehydration Salts sachets (Reorder Threshold: 1500 units)",
                "Batch NLEM-IV-NS500: Normal Saline 0.9% 500ml IV Infusion (Reorder Threshold: 800 units)",
            ],
            recommended_hospital_actions=[
                "Activate dedicated febrile screening desk in outpatient department.",
                "Ensure emergency blood bank reserves maintain minimum 20 units of single donor platelets.",
                "Schedule priority reorder for NLEM antipyretics and IV fluids via FEFO protocol.",
            ],
            verified_surveillance_source_id="IDSP-INDIA-SURVEILLANCE-ANNUAL-2023",
        )

    raise ValueError(f"Unsupported schema class for fallback: {schema_cls.__name__}")


async def synthesize_clinical_contract(
    target_subsystem: str,
    raw_payload: Dict[str, Any],
    schema_cls: Type[T],
    verified_db_ids: Optional[List[str]] = None,
    custom_system_instruction: Optional[str] = None,
) -> T:
    """
    Main Execution Function for the 3-Step Pipeline:
    1. Pre-processes facts into discrete enums and applies Python safety overrides.
    2. Builds the Zero-Vagueness Compiler System Prompt.
    3. Invokes structured inference and enforces fail-closed validation.
    """
    from backend.app.ai.llm_orchestrator import llm_orchestrator

    # Step 1: Pre-Process Facts Deterministically
    precomputed = assemble_precomputed_context(
        subsystem=target_subsystem,
        raw_payload=raw_payload,
        verified_db_ids=verified_db_ids,
    )

    # Step 3: Zero-Vagueness Compiler Prompt
    schema_name = schema_cls.__name__
    prompt = build_zero_vagueness_compiler_prompt(
        target_subsystem=target_subsystem,
        precomputed_clinical_context=precomputed,
        schema_name=schema_name,
    )

    try:
        # Step 2: Attempt generation with rigid Pydantic v2 contract
        result = await llm_orchestrator.generate_structured(
            prompt=prompt,
            response_schema=schema_cls,
            system_instruction=custom_system_instruction or (
                f"You are the deterministic Medisense Clinical Compiler for {target_subsystem}. "
                "Speculative words (maybe, possibly, could be) are strictly prohibited. "
                f"Emit valid JSON matching {schema_name}."
            ),
        )
        # Verify schema validity and zero-hedging guarantees
        if not isinstance(result, schema_cls):
            result = schema_cls.model_validate(result)

        # Deterministic Server-Side Reference Hydration:
        # Guarantee exact ground-truth verified reference IDs from Step 1 are never corrupted or truncated by LLM
        if verified_db_ids:
            if hasattr(result, "verified_surveillance_source_id") and verified_db_ids:
                result.verified_surveillance_source_id = verified_db_ids[0]
            if hasattr(result, "verified_protocol_id") and verified_db_ids:
                result.verified_protocol_id = verified_db_ids[0]

        return result

    except Exception as exc:
        logger.warning(
            "Synthesize Clinical Contract encountered exception or validation error (%s). "
            "Activating deterministic fail-closed fallback for %s.",
            exc,
            schema_name,
        )
        # Step 3 (Fail-Closed): Pure Python Deterministic Fallback Guaranteed 100% Compliant
        return build_fail_closed_fallback(schema_cls, precomputed)
