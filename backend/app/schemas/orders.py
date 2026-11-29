"""
backend/app/schemas/orders.py
Pydantic v2 schemas for Computerized Physician Order Entry (CPOE) and Nursing Task Interoperability.
Validates structured physician orders, execution states, catalog codes, and closed-loop results.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator


class OrderTypeEnum(str, Enum):
    LAB_TEST = "LAB_TEST"
    IMAGING = "IMAGING"
    NURSING_CARE = "NURSING_CARE"


class OrderUrgencyEnum(str, Enum):
    STAT = "STAT"
    URGENT = "URGENT"
    ROUTINE = "ROUTINE"


class OrderStatusEnum(str, Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    DISCONTINUED = "DISCONTINUED"


class ResultRecordTypeEnum(str, Enum):
    LAB_RESULTS = "clinical.lab_results"
    VITALS = "clinical.vitals"
    MEDICAL_IMAGES = "imaging.medical_images"


# Authoritative Order Code Catalog for MediSense CPOE
ORDER_CODE_CATALOG: Dict[str, Dict[str, str]] = {
    # LAB_TEST: standard hematology and chemistry biomarkers
    "PLT": {"type": "LAB_TEST", "name": "Platelet Count", "unit": "/µL"},
    "777-3": {"type": "LAB_TEST", "name": "Platelet Count (LOINC 777-3)", "unit": "/µL"},
    "ALT": {"type": "LAB_TEST", "name": "Alanine Aminotransferase (ALT)", "unit": "U/L"},
    "1742-6": {"type": "LAB_TEST", "name": "Alanine Aminotransferase (LOINC 1742-6)", "unit": "U/L"},
    "AST": {"type": "LAB_TEST", "name": "Aspartate Aminotransferase (AST)", "unit": "U/L"},
    "1920-8": {"type": "LAB_TEST", "name": "Aspartate Aminotransferase (LOINC 1920-8)", "unit": "U/L"},
    "TBIL": {"type": "LAB_TEST", "name": "Total Bilirubin", "unit": "mg/dL"},
    "1975-2": {"type": "LAB_TEST", "name": "Total Bilirubin (LOINC 1975-2)", "unit": "mg/dL"},
    "CREAT": {"type": "LAB_TEST", "name": "Serum Creatinine", "unit": "mg/dL"},
    "2160-0": {"type": "LAB_TEST", "name": "Serum Creatinine (LOINC 2160-0)", "unit": "mg/dL"},
    "CBC": {"type": "LAB_TEST", "name": "Complete Blood Count Panel", "unit": "panel"},
    "CMP": {"type": "LAB_TEST", "name": "Comprehensive Metabolic Panel", "unit": "panel"},
    "BMP": {"type": "LAB_TEST", "name": "Basic Metabolic Panel", "unit": "panel"},
    "WBC": {"type": "LAB_TEST", "name": "White Blood Cell Count", "unit": "10^3/µL"},
    "HGB": {"type": "LAB_TEST", "name": "Hemoglobin", "unit": "g/dL"},
    "HCT": {"type": "LAB_TEST", "name": "Hematocrit", "unit": "%"},
    "BUN": {"type": "LAB_TEST", "name": "Blood Urea Nitrogen", "unit": "mg/dL"},
    "GLUCOSE": {"type": "LAB_TEST", "name": "Blood Glucose", "unit": "mg/dL"},
    "ELECTROLYTES": {"type": "LAB_TEST", "name": "Electrolyte Panel", "unit": "panel"},
    "CRP": {"type": "LAB_TEST", "name": "C-Reactive Protein", "unit": "mg/L"},
    "TROPONIN": {"type": "LAB_TEST", "name": "Cardiac Troponin I", "unit": "ng/mL"},
    "D_DIMER": {"type": "LAB_TEST", "name": "D-Dimer Quantitative", "unit": "ng/mL"},

    # IMAGING: 2D chest radiograph & related modalities
    "CR": {"type": "IMAGING", "name": "2D Chest Radiograph (CR/X-Ray)", "modality": "CR"},
    "CHEST_XRAY": {"type": "IMAGING", "name": "Chest X-Ray AP/PA", "modality": "CR"},
    "XRAY_CHEST_2D": {"type": "IMAGING", "name": "Chest Radiograph 2-View", "modality": "CR"},
    "CXR": {"type": "IMAGING", "name": "Chest X-Ray (CXR)", "modality": "CR"},

    # NURSING_CARE: Direct telemetry & nursing actions (acknowledgment-only)
    "NEWS2_FREQ": {"type": "NURSING_CARE", "name": "Frequent NEWS2 Telemetry Protocol", "action": "vitals_monitoring"},
    "FLUID_BAL": {"type": "NURSING_CARE", "name": "Strict Fluid Intake & Output Charting", "action": "intake_output"},
    "O2_TITRATION": {"type": "NURSING_CARE", "name": "Supplemental O2 Titration to Target SpO2 94-98%", "action": "respiratory_support"},
    "WOUND_DRESSING": {"type": "NURSING_CARE", "name": "Aseptic Wound Dressing & Inspection", "action": "wound_care"},
    "NEURO_CHECK": {"type": "NURSING_CARE", "name": "Neurological Assessment & ACVPU Check Q4H", "action": "neuro_monitoring"},
    "GLUCOSE_CHECK": {"type": "NURSING_CARE", "name": "Point-of-Care Capillary Blood Glucose", "action": "poc_glucose"},
    "FALL_PRECAUTIONS": {"type": "NURSING_CARE", "name": "High Fall Risk Safety Protocol & Bed Alarms", "action": "safety_precautions"},
    "IV_ACCESS": {"type": "NURSING_CARE", "name": "Peripheral IV Access Placement & Patency Check", "action": "vascular_access"},
    "BEDREST": {"type": "NURSING_CARE", "name": "Strict Bedrest with DVT Prophylaxis", "action": "mobility_restriction"},
}


class PhysicianOrderCreateRequest(BaseModel):
    order_type: OrderTypeEnum = Field(..., description="Order category: LAB_TEST, IMAGING, or NURSING_CARE")
    order_code: str = Field(..., description="Validated standardized catalog code (e.g. PLT, CR, NEWS2_FREQ)")
    order_title: str = Field(..., min_length=3, max_length=255, description="Clinical order title")
    clinical_instructions: Optional[str] = Field(default=None, max_length=2000, description="Physician clinical instructions for nurse")
    urgency: OrderUrgencyEnum = Field(default=OrderUrgencyEnum.ROUTINE, description="Urgency level: STAT, URGENT, ROUTINE")
    idempotency_key: Optional[str] = Field(default=None, max_length=64, description="Client idempotency key unique per doctor")

    @field_validator("order_code")
    @classmethod
    def validate_code_in_catalog(cls, v: str, info) -> str:
        code = v.strip().upper()
        if code not in ORDER_CODE_CATALOG:
            valid_codes = ", ".join(list(ORDER_CODE_CATALOG.keys())[:10]) + "..."
            raise ValueError(f"Invalid order_code '{v}'. Must be a recognized catalog code. Examples: {valid_codes}")
        order_type = info.data.get("order_type")
        if order_type:
            expected_type = ORDER_CODE_CATALOG[code]["type"]
            type_str = order_type.value if hasattr(order_type, "value") else str(order_type)
            if expected_type != type_str:
                raise ValueError(f"Order code '{code}' belongs to category '{expected_type}', not '{type_str}'")
        return code


class PhysicianOrderDiscontinueRequest(BaseModel):
    discontinue_reason: str = Field(..., min_length=10, max_length=1000, description="Mandatory clinical justification for discontinuing order")


class PhysicianOrderFulfillRequest(BaseModel):
    completion_notes: Optional[str] = Field(default=None, max_length=1000, description="Clinical notes on order execution")


class PhysicianOrderResponse(BaseModel):
    id: UUID
    patient_id: UUID
    doctor_id: UUID
    order_type: str
    order_code: str
    order_title: str
    clinical_instructions: Optional[str] = None
    urgency: str
    status: str
    assigned_nurse_id: Optional[UUID] = None
    completed_by: Optional[UUID] = None
    completed_at: Optional[datetime] = None
    discontinued_by: Optional[UUID] = None
    discontinued_at: Optional[datetime] = None
    discontinue_reason: Optional[str] = None
    result_record_type: Optional[str] = None
    result_record_id: Optional[UUID] = None
    idempotency_key: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    # Presentation enrichments
    doctor_name: Optional[str] = None
    patient_name: Optional[str] = None
    completed_by_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class PhysicianOrderQueueResponse(BaseModel):
    orders: List[PhysicianOrderResponse]
    total: int
    stat_count: int
    urgent_count: int
    routine_count: int
