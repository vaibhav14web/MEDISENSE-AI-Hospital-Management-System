"""
backend/app/safety/rx_indication_advisory.py
Deterministic Non-Blocking Positive Indication Concordance Advisory.

Complements (and NEVER modifies) the existing 6-stage fail-closed
`PrescriptionSafetyGate` in `rx_safety_gate.py`.

Purpose:
- Checks whether each drafted medication's therapeutic class has a documented
  concordant ICD-10 indication among the patient's active/suspected diagnoses
  or candidate_diagnoses (e.g., flags prescribing an antidiabetic like Metformin
  when the only documented diagnosis is J00 Common Cold).
- Strictly non-blocking (`blocks_commit = False`) advisory for physician review.
- Never invents medical facts: any drug class not present in the deterministic
  WHO/ATC-aligned indication map is marked `concordance_status="needs_human_source"`.
"""
from __future__ import annotations

from typing import Dict, List, Literal, Optional, Sequence, Set, Tuple
from uuid import UUID

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models.clinical import Diagnosis
from backend.app.db.models.pharmacy import Medication
from backend.app.safety.rx_schemas import RxDraftItem


# Deterministic therapeutic drug_class (lowercase) -> (expected ICD-10 prefixes, clinical label)
# Aligned with standard WHO ICD-10 chapters and ATC therapeutic categories.
DRUG_CLASS_ICD10_INDICATIONS: Dict[str, Tuple[Tuple[str, ...], str]] = {
    # Endocrine / Diabetes
    "biguanide": (("E10", "E11", "E13", "E14", "O24", "E28.2"), "Diabetes mellitus / insulin resistance"),
    "antidiabetic": (("E10", "E11", "E13", "E14", "O24"), "Diabetes mellitus"),
    "sulfonylurea": (("E11", "E13", "E14"), "Type 2 diabetes mellitus"),
    "dpp4_inhibitor": (("E11", "E13", "E14"), "Type 2 diabetes mellitus"),
    "insulin": (("E10", "E11", "E13", "E14", "O24"), "Diabetes mellitus"),
    # Cardiovascular / Antihypertensive / Lipid
    "ace_inhibitor": (("I10", "I11", "I12", "I13", "I15", "I25", "I50", "N18"), "Hypertension / heart failure / CKD"),
    "arb": (("I10", "I11", "I12", "I13", "I15", "I50", "N18"), "Hypertension / heart failure / CKD"),
    "ccb": (("I10", "I11", "I12", "I13", "I15", "I20"), "Hypertension / angina"),
    "beta_blocker": (("I10", "I20", "I21", "I25", "I47", "I48", "I50", "E05", "G43"), "Hypertension / CAD / arrhythmia / migraine / hyperthyroidism"),
    "antihypertensive": (("I10", "I11", "I12", "I13", "I15"), "Hypertension"),
    "statin": (("E78", "I20", "I21", "I25", "I63", "I70"), "Dyslipidemia / atherosclerotic cardiovascular disease"),
    "anticoagulant": (("I26", "I48", "I80", "I82", "Z95"), "Thromboembolism / atrial fibrillation / prosthetic valve"),
    "antiplatelet": (("I20", "I21", "I25", "I63", "I70", "I73"), "Ischemic heart disease / stroke / vascular disease"),
    # Respiratory / Cold / Allergy
    "antihistamine": (("J00", "J01", "J02", "J06", "J30", "L50", "T78"), "Common cold / allergic rhinitis / urticaria / allergy"),
    "antitussive": (("J00", "J06", "J20", "R05"), "Dry cough / upper respiratory infection / acute bronchitis"),
    "mucolytic": (("J00", "J06", "J20", "J40", "J42", "J44", "R05"), "Productive cough / bronchitis / COPD"),
    "expectorant": (("J00", "J06", "J20", "J40", "R05"), "Productive cough / acute respiratory infection"),
    "bronchodilator": (("J44", "J45", "J46", "J20"), "Asthma / COPD / bronchospasm"),
    # Gastrointestinal / Diarrhea / Hydration
    "ors": (("A00", "A01", "A02", "A03", "A04", "A08", "A09", "E86", "K52", "R19.7"), "Acute diarrhea / gastroenteritis / dehydration"),
    "antidiarrheal": (("A08", "A09", "K52", "K58", "R19.7"), "Acute non-dysenteric diarrhea / gastroenteritis"),
    "zinc_supplement": (("A08", "A09", "E60", "K52", "R19.7"), "Acute diarrhea adjunct / zinc deficiency"),
    "ppi": (("K20", "K21", "K25", "K26", "K27", "K29", "K30"), "GERD / peptic ulcer / gastritis / dyspepsia"),
    "antiemetic": (("A08", "A09", "K21", "K30", "R11", "G43", "H81"), "Nausea / vomiting / gastroenteritis / vertigo"),
    # Analgesic / Antipyretic / NSAID
    "analgesic": (("A90", "A01", "B34", "B54", "J00", "J02", "J06", "J18", "G43", "M13", "M19", "M54", "R50", "R51", "R52"), "Fever / pain / viral illness / headache / musculoskeletal pain"),
    "antipyretic": (("A90", "A01", "B34", "B54", "J00", "J06", "J18", "R50"), "Fever / febrile illness"),
    "nsaid": (("M13", "M19", "M25", "M54", "M79", "G43", "R51", "R52"), "Inflammatory / musculoskeletal pain / headache (when not contraindicated)"),
    # Antimicrobials
    "antibiotic": (("A01", "A02", "A03", "A04", "A15", "A41", "J01", "J02", "J03", "J15", "J18", "L01", "L03", "N39"), "Suspected or confirmed bacterial infection"),
    "fluoroquinolone": (("A01", "A03", "A04", "J15", "J18", "N39"), "Bacterial UTI / enteric / respiratory infection"),
    "macrolide": (("A01", "J02", "J03", "J15", "J18", "J20"), "Bacterial respiratory / enteric infection"),
    "penicillin": (("J02", "J03", "J15", "J18", "L01", "L03", "N39"), "Bacterial infection"),
    "cephalosporin": (("A01", "J15", "J18", "N39", "A41"), "Bacterial infection"),
    "antimalarial": (("B50", "B51", "B52", "B53", "B54"), "Malaria"),
    "antitubercular": (("A15", "A16", "A17", "A18", "A19"), "Tuberculosis"),
}


class IndicationAdvisoryItem(BaseModel):
    medication_id: Optional[UUID] = None
    medication_name: str
    drug_class: Optional[str] = None
    concordance_status: Literal[
        "CONCORDANT",
        "MISMATCH_ADVISORY",
        "NO_DIAGNOSIS_DOCUMENTED",
        "needs_human_source",
    ]
    severity: Literal["info", "moderate"] = "info"
    blocks_commit: bool = False
    documented_icd10_codes: List[str] = Field(default_factory=list)
    expected_indication_summary: Optional[str] = None
    advisory_message: str


class IndicationAdvisoryResult(BaseModel):
    patient_id: UUID
    evaluated_items_count: int
    mismatch_count: int
    needs_human_source_count: int
    advisories: List[IndicationAdvisoryItem] = Field(default_factory=list)
    summary: str


def _code_matches_prefixes(icd_code: str, prefixes: Sequence[str]) -> bool:
    norm = (icd_code or "").strip().upper()
    if not norm:
        return False
    return any(norm.startswith(p.upper()) for p in prefixes)


async def evaluate_prescription_indications(
    db: AsyncSession,
    patient_id: UUID,
    draft_items: List[RxDraftItem],
    candidate_diagnoses: Optional[List[str]] = None,
) -> IndicationAdvisoryResult:
    """
    Evaluates positive indication concordance for a batch of drafted medications
    against active/suspected patient diagnoses plus any supplied `candidate_diagnoses`.
    Always non-blocking (`blocks_commit = False`).
    """
    # 1. Gather active/suspected ICD-10 diagnosis codes
    stmt_diag = select(Diagnosis.diagnosis_code).where(
        Diagnosis.patient_id == patient_id,
        Diagnosis.status.in_(["active", "suspected"]),
    )
    res_diag = await db.execute(stmt_diag)
    active_codes: Set[str] = {r[0].strip().upper() for r in res_diag.all() if r[0]}
    if candidate_diagnoses:
        active_codes.update(c.strip().upper() for c in candidate_diagnoses if c and c.strip())

    sorted_codes = sorted(active_codes)
    advisories: List[IndicationAdvisoryItem] = []

    for item in draft_items:
        med: Optional[Medication] = None
        if item.matched_medication_id is not None:
            med_res = await db.execute(
                select(Medication).where(Medication.id == item.matched_medication_id)
            )
            med = med_res.scalar_one_or_none()

        med_name = med.name if med else item.raw_drug_mention
        drug_class = (med.drug_class or "").strip().lower() if med else ""

        if not drug_class or drug_class not in DRUG_CLASS_ICD10_INDICATIONS:
            advisories.append(
                IndicationAdvisoryItem(
                    medication_id=med.id if med else item.matched_medication_id,
                    medication_name=med_name,
                    drug_class=drug_class or None,
                    concordance_status="needs_human_source",
                    severity="info",
                    blocks_commit=False,
                    documented_icd10_codes=sorted_codes,
                    expected_indication_summary="needs_human_source",
                    advisory_message=(
                        f"Indication concordance map for '{med_name}' (class: '{drug_class or 'unspecified'}') "
                        f"is not defined in deterministic table (needs_human_source). Clinician verification required."
                    ),
                )
            )
            continue

        expected_prefixes, expected_label = DRUG_CLASS_ICD10_INDICATIONS[drug_class]

        if not sorted_codes:
            advisories.append(
                IndicationAdvisoryItem(
                    medication_id=med.id if med else item.matched_medication_id,
                    medication_name=med_name,
                    drug_class=drug_class,
                    concordance_status="NO_DIAGNOSIS_DOCUMENTED",
                    severity="moderate",
                    blocks_commit=False,
                    documented_icd10_codes=[],
                    expected_indication_summary=expected_label,
                    advisory_message=(
                        f"No active or candidate ICD-10 diagnosis is documented for '{med_name}' "
                        f"(typical indication: {expected_label}). Document clinical indication for audit completeness."
                    ),
                )
            )
            continue

        is_concordant = any(_code_matches_prefixes(code, expected_prefixes) for code in sorted_codes)
        if is_concordant:
            advisories.append(
                IndicationAdvisoryItem(
                    medication_id=med.id if med else item.matched_medication_id,
                    medication_name=med_name,
                    drug_class=drug_class,
                    concordance_status="CONCORDANT",
                    severity="info",
                    blocks_commit=False,
                    documented_icd10_codes=sorted_codes,
                    expected_indication_summary=expected_label,
                    advisory_message=f"'{med_name}' is concordant with documented ICD-10 diagnosis ({', '.join(sorted_codes)}).",
                )
            )
        else:
            advisories.append(
                IndicationAdvisoryItem(
                    medication_id=med.id if med else item.matched_medication_id,
                    medication_name=med_name,
                    drug_class=drug_class,
                    concordance_status="MISMATCH_ADVISORY",
                    severity="moderate",
                    blocks_commit=False,
                    documented_icd10_codes=sorted_codes,
                    expected_indication_summary=expected_label,
                    advisory_message=(
                        f"Positive indication advisory: '{med_name}' (class: {drug_class}, typical indication: {expected_label}) "
                        f"does not match documented ICD-10 codes [{', '.join(sorted_codes)}]. "
                        f"Verify intended indication or update active diagnosis list."
                    ),
                )
            )

    mismatch_count = sum(1 for a in advisories if a.concordance_status == "MISMATCH_ADVISORY")
    needs_source_count = sum(1 for a in advisories if a.concordance_status == "needs_human_source")
    summary = (
        f"Evaluated {len(advisories)} medication item(s): "
        f"{mismatch_count} indication mismatch advisory(ies), "
        f"{needs_source_count} unmapped class(es) marked needs_human_source."
    )

    return IndicationAdvisoryResult(
        patient_id=patient_id,
        evaluated_items_count=len(advisories),
        mismatch_count=mismatch_count,
        needs_human_source_count=needs_source_count,
        advisories=advisories,
        summary=summary,
    )
