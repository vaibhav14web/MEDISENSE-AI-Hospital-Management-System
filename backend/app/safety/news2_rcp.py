"""
backend/app/safety/news2_rcp.py
Official 7-Parameter Royal College of Physicians (RCP) NEWS2 Calculation Engine.
Deterministic, zero LLM dependency.
Supports Scale 1 (Standard) and Scale 2 (Hypercapnic Respiratory Failure / COPD target 88-92%).
Enforces clinical risk banding and automatic escalation alert creation.
"""
from enum import Enum
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text


class News2RiskBand(str, Enum):
    LOW = "LOW"
    LOW_MEDIUM = "LOW_MEDIUM"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class News2Input(BaseModel):
    respiratory_rate: int = Field(..., ge=5, le=80, description="Breaths per minute")
    oxygen_saturation: float = Field(..., ge=50.0, le=100.0, description="SpO2 percentage (50-100)")
    spo2_scale: int = Field(default=1, ge=1, le=2, description="Scale 1 (standard) or Scale 2 (hypercapnic target 88-92%)")
    is_on_supplemental_o2: bool = Field(default=False, description="True if on oxygen, False if on room air")
    systolic_bp: int = Field(..., ge=40, le=300, description="Systolic Blood Pressure in mmHg")
    diastolic_bp: Optional[int] = Field(default=None, ge=20, le=200, description="Diastolic Blood Pressure in mmHg")
    heart_rate: int = Field(..., ge=20, le=300, description="Heart rate / pulse in beats per minute")
    consciousness_level: str = Field(default="A", description="ACVPU scale: 'A', 'C', 'V', 'P', 'U'")
    temperature: float = Field(..., ge=25.0, le=45.0, description="Body temperature in Celsius")
    patient_id: Optional[UUID] = Field(default=None, description="Patient UUID for DB escalation")

    @field_validator("consciousness_level")
    @classmethod
    def validate_acvpu(cls, v: str) -> str:
        v_upper = v.strip().upper()
        if v_upper not in {"A", "C", "V", "P", "U"}:
            raise ValueError(f"Invalid ACVPU consciousness code: '{v}'. Must be one of: A, C, V, P, U")
        return v_upper


class News2ParameterScores(BaseModel):
    respiratory_rate: int
    oxygen_saturation: int
    supplemental_o2: int
    systolic_bp: int
    heart_rate: int
    consciousness: int
    temperature: int


class News2Result(BaseModel):
    total_score: int = Field(..., ge=0, le=20)
    risk_band: News2RiskBand
    parameter_scores: News2ParameterScores
    has_single_red_param: bool
    auto_escalate: bool
    clinical_action: str
    escalation_id: Optional[UUID] = None


# -----------------------------------------------------------------------------
# Parameter Scoring Functions
# -----------------------------------------------------------------------------

def score_respiratory_rate(rr: int) -> int:
    """RCP NEWS2 Respiration Rate: <=8 (3), 9-11 (1), 12-20 (0), 21-24 (2), >=25 (3)."""
    if rr <= 8 or rr >= 25:
        return 3
    elif 21 <= rr <= 24:
        return 2
    elif 9 <= rr <= 11:
        return 1
    return 0


def score_oxygen_saturation(spo2: float, scale: int = 1, on_o2: bool = False) -> int:
    """
    RCP NEWS2 SpO2 Scoring:
    Scale 1: <=91 (3), 92-93 (2), 94-95 (1), >=96 (0).
    Scale 2 (Hypercapnic target 88-92%):
      - If on room air: <=83 (3), 84-85 (2), 86-87 (1), >=88 (0).
      - If on supplemental O2: <=83 (3), 84-85 (2), 86-87 (1), 88-92 (0), 93-94 (1), 95-96 (2), >=97 (3).
    """
    s = round(float(spo2))
    if scale == 1:
        if s <= 91:
            return 3
        elif s <= 93:
            return 2
        elif s <= 95:
            return 1
        return 0
    elif scale == 2:
        if s <= 83:
            return 3
        elif s <= 85:
            return 2
        elif s <= 87:
            return 1
        elif not on_o2:
            return 0  # >= 88 on air scores 0
        else:
            if s <= 92:
                return 0
            elif s <= 94:
                return 1
            elif s <= 96:
                return 2
            return 3
    else:
        raise ValueError(f"Invalid spo2_scale: {scale}. Must be 1 or 2.")


def score_supplemental_oxygen(on_o2: bool) -> int:
    """Supplemental Oxygen: Room Air (0), Oxygen (2)."""
    return 2 if on_o2 else 0


def score_systolic_bp(sbp: int) -> int:
    """Systolic BP: <=90 (3), 91-100 (2), 101-110 (1), 111-219 (0), >=220 (3)."""
    if sbp <= 90 or sbp >= 220:
        return 3
    elif 91 <= sbp <= 100:
        return 2
    elif 101 <= sbp <= 110:
        return 1
    return 0


def score_heart_rate(hr: int) -> int:
    """Heart Rate: <=40 (3), 41-50 (1), 51-90 (0), 91-110 (1), 111-130 (2), >=131 (3)."""
    if hr <= 40 or hr >= 131:
        return 3
    elif 111 <= hr <= 130:
        return 2
    elif (41 <= hr <= 50) or (91 <= hr <= 110):
        return 1
    return 0


def score_consciousness(acvpu: str) -> int:
    """Consciousness: 'A' (0), 'C'/'V'/'P'/'U' (3)."""
    code = acvpu.strip().upper()
    if code == "A":
        return 0
    elif code in {"C", "V", "P", "U"}:
        return 3
    raise ValueError(f"Invalid consciousness code: {acvpu}")


def score_temperature(temp: float) -> int:
    """Temperature: <=35.0 (3), 35.1-36.0 (1), 36.1-38.0 (0), 38.1-39.0 (1), >=39.1 (2)."""
    t = round(float(temp), 1)
    if t <= 35.0:
        return 3
    elif t >= 39.1:
        return 2
    elif (35.1 <= t <= 36.0) or (38.1 <= t <= 39.0):
        return 1
    return 0


# -----------------------------------------------------------------------------
# Clinical Risk Band & Action Guidance
# -----------------------------------------------------------------------------

def determine_risk_band(total_score: int, max_single_param_score: int) -> News2RiskBand:
    """
    RCP NEWS2 Risk Band Rules:
    - Aggregate 0-4 (with no single parameter == 3) -> LOW
    - Single parameter == 3 (with aggregate < 5) -> LOW_MEDIUM
    - Aggregate 5-6 -> MEDIUM
    - Aggregate >= 7 -> HIGH
    """
    if total_score >= 7:
        return News2RiskBand.HIGH
    elif total_score >= 5:
        return News2RiskBand.MEDIUM
    elif max_single_param_score >= 3:
        return News2RiskBand.LOW_MEDIUM
    return News2RiskBand.LOW


def get_clinical_action(band: News2RiskBand) -> str:
    actions = {
        News2RiskBand.LOW: "Routine ward/OPD monitoring. Minimum 12-hourly observations.",
        News2RiskBand.LOW_MEDIUM: "Urgent review by registered nurse and attending clinician. Competent ward-based escalation.",
        News2RiskBand.MEDIUM: "Urgent review by clinician with acute competencies (medical registrar or higher). Minimum 1-hourly monitoring.",
        News2RiskBand.HIGH: "EMERGENCY: Immediate assessment by critical care outreach team (CCOT) or ICU registrar. Continuous vital monitoring and casualty transfer."
    }
    return actions[band]


# -----------------------------------------------------------------------------
# Core Pure Calculation Function
# -----------------------------------------------------------------------------

def calculate_news2(vitals: News2Input) -> News2Result:
    """
    Pure in-memory calculation of the 7-parameter RCP NEWS2 score.
    Returns News2Result with exact parameter scores, risk band, and escalation flag.
    """
    s_rr = score_respiratory_rate(vitals.respiratory_rate)
    s_spo2 = score_oxygen_saturation(vitals.oxygen_saturation, vitals.spo2_scale, vitals.is_on_supplemental_o2)
    s_o2 = score_supplemental_oxygen(vitals.is_on_supplemental_o2)
    s_sbp = score_systolic_bp(vitals.systolic_bp)
    s_hr = score_heart_rate(vitals.heart_rate)
    s_c = score_consciousness(vitals.consciousness_level)
    s_temp = score_temperature(vitals.temperature)

    param_scores = News2ParameterScores(
        respiratory_rate=s_rr,
        oxygen_saturation=s_spo2,
        supplemental_o2=s_o2,
        systolic_bp=s_sbp,
        heart_rate=s_hr,
        consciousness=s_c,
        temperature=s_temp,
    )

    all_scores = [s_rr, s_spo2, s_o2, s_sbp, s_hr, s_c, s_temp]
    total_score = sum(all_scores)
    max_single = max(all_scores)

    risk_band = determine_risk_band(total_score, max_single)
    auto_escalate = (total_score >= 7)

    return News2Result(
        total_score=total_score,
        risk_band=risk_band,
        parameter_scores=param_scores,
        has_single_red_param=(max_single >= 3),
        auto_escalate=auto_escalate,
        clinical_action=get_clinical_action(risk_band),
        escalation_id=None
    )


# -----------------------------------------------------------------------------
# Asynchronous Database Integration Helper
# -----------------------------------------------------------------------------

async def calculate_and_record_news2(
    vitals: News2Input,
    db: Optional[AsyncSession] = None
) -> News2Result:
    """
    Computes NEWS2 and, if total_score >= 7 and an active DB session is supplied,
    automatically inserts an unacknowledged emergency escalation into clinical.triage_escalations.
    """
    result = calculate_news2(vitals)

    if result.auto_escalate and db is not None and vitals.patient_id is not None:
        query = text("""
            INSERT INTO clinical.triage_escalations (
                patient_id,
                triggered_by_rule,
                urgency_level,
                status
            ) VALUES (
                :patient_id,
                :triggered_by_rule,
                'EMERGENCY',
                'unacknowledged'
            )
            RETURNING id;
        """)
        db_res = await db.execute(query, {
            "patient_id": vitals.patient_id,
            "triggered_by_rule": f"NEWS2_HIGH_RISK:{result.total_score}"
        })
        await db.commit()
        row = db_res.fetchone()
        if row:
            result.escalation_id = row[0]

    return result

