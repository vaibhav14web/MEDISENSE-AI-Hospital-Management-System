"""
backend/app/safety/rx_schemas.py
Pydantic v2 schemas for prescription draft safety validation and atomic commit.
"""
from typing import List, Literal, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class RxDraftItem(BaseModel):
    raw_drug_mention: str
    matched_medication_id: Optional[UUID] = None
    dose_mg_per_administration: Optional[float] = Field(default=None, ge=0.0)
    doses_per_day: int = Field(default=1, ge=1, le=12)
    frequency_label: str = Field(default="OD", description="OD, BD, TDS, QID, SOS, etc.")
    duration_days: int = Field(default=5, ge=1, le=365)
    route: Literal["ORAL", "IV", "IM", "TOPICAL", "INHALATION", "Oral", "oral"] = "ORAL"
    instructions: Optional[str] = None


class SafetyAlert(BaseModel):
    stage: int = Field(description="Stage number 1 to 6")
    alert_type: str = Field(
        description="FORMULARY_UNMAPPED, DIRECT_DRUG_ALLERGY, DRUG_CLASS_ALLERGY, "
                    "DRUG_DRUG_INTERACTION, DUPLICATE_CLASS_THERAPY, DUPLICATE_MEDICATION, "
                    "MAX_DAILY_DOSE_EXCEEDED, DRUG_DISEASE_CONTRAINDICATION, DRUG_LAB_CONTRAINDICATION"
    )
    severity: Literal["mild", "moderate", "severe", "contraindicated"]
    title: str
    description: str
    clinical_rationale: Optional[str] = None
    management_recommendation: Optional[str] = None
    blocks_commit: bool = False
    offending_drug_id: Optional[UUID] = None
    offending_drug_name: Optional[str] = None
    recommended_alternatives: List[dict] = []


class RxSafetyValidationResult(BaseModel):
    is_commit_blocked: bool
    has_unmapped_formulary_lock: bool
    requires_override: bool
    alerts: List[SafetyAlert] = []
    summary: str


class PrescriptionCommitRequest(BaseModel):
    patient_id: UUID
    medical_record_id: Optional[UUID] = None
    items: List[RxDraftItem] = Field(default_factory=list)
    candidate_diagnoses: Optional[List[str]] = None
    override_reason: Optional[str] = None


class PrescriptionCommitResponse(BaseModel):
    status: Literal["committed"]
    prescription_ids: List[UUID]
    alerts_triggered_count: int
    overridden_alerts_count: int
    summary: str

