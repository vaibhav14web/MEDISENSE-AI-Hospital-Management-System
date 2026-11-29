"""
backend/app/schemas/doctor_workbench.py
Structured diagnostic and prescription safety abstraction schemas for the Doctor Workbench.
Translates raw TreeSHAP log-odds and ML outputs into human-readable clinical rationale,
enforcing OOD acute febrile guards and structured 1-click alternative medication recommendations.
"""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class AlternativeMedicationOption(BaseModel):
    medication_id: Optional[str] = None
    name: str = Field(..., description="Trade or generic medication name")
    dosage: str = Field(default="500 mg", description="Recommended standard dosage")
    frequency: str = Field(default="OD", description="Dosing frequency (OD, BD, TDS)")
    route: str = Field(default="ORAL", description="Route of administration")
    duration: str = Field(default="5 days", description="Suggested therapy duration")
    rationale: str = Field(..., description="Clinical reason why this alternative is safe")


class SafetyGateAlert(BaseModel):
    stage: int = Field(..., ge=1, le=6, description="Safety check stage 1 to 6")
    stage_name: str = Field(..., description="Stage title, e.g. Drug-Allergy or Organ Clearance")
    alert_type: str = Field(..., description="Canonical alert code")
    severity: Literal["BLOCKING", "WARNING", "INFO"] = Field(default="BLOCKING")
    medication_name: str = Field(..., description="Target prescribed medication")
    clinical_rationale: str = Field(..., description="Clear, plain-language clinical explanation")
    can_override_with_justification: bool = Field(default=True)
    recommended_alternatives: List[AlternativeMedicationOption] = Field(
        default_factory=list,
        description="1-click alternative medication options ready for physician adoption",
    )


class CleanDiagnosticPrediction(BaseModel):
    rank: int
    disease_name: str
    icd10_code: str
    confidence_tier: Literal["HIGH", "MODERATE", "LOW"]
    raw_probability: Optional[float] = None
    key_supporting_factors: List[str] = Field(
        default_factory=list,
        description="Plain-language clinical factors explaining the differential (from TreeSHAP)",
    )


class CleanHepaticRiskAssessment(BaseModel):
    model_id: str = "ML-2A_ILPD_LIVER_XGB_10FEAT"
    status: Literal["EVALUATED", "SUPPRESSED_OOD_FEBRILE"]
    is_ood_suppressed: bool
    explanation: str
    chronic_risk_probability: Optional[float] = None
    risk_tier: Literal["LOW", "MODERATE", "HIGH", "SUPPRESSED_OOD"]
    key_supporting_factors: List[str] = Field(default_factory=list)


class DoctorDiagnosticBundle(BaseModel):
    patient_id: str
    prediction_id: Optional[str] = None
    latest_prediction_id: Optional[str] = None
    differentials: List[CleanDiagnosticPrediction]
    hepatic_risk: CleanHepaticRiskAssessment
    extracted_symptoms: List[str] = Field(default_factory=list)
    recent_lab_highlights: List[str] = Field(default_factory=list)


# Re-export Zero-Vagueness Clinical Compiler contracts for convenience
from backend.app.safety.clinical_compiler import (  # noqa: E402
    StructuredDoctorSOAP,
    StructuredDifferentialCandidate,
    StructuredNurseHandover,
    StructuredPatientTriage,
    StructuredAdminReadiness,
    ZeroVaguenessBaseModel,
    validate_zero_clinical_hedging,
)


