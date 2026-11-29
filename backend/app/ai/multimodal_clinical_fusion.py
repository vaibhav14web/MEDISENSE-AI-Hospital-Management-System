"""
backend/app/ai/multimodal_clinical_fusion.py
Multimodal Clinical Fusion Engine (Fuses Symptoms + Vitals + Labs + Medical Imaging + RAG).

Solves Critique 6 ("Models Run in Silos") without modifying any existing safety gates:
  - Deterministic Safety Layer: RCP NEWS2 (`news2_rcp.py`) + Red-Flag Circuit Breaker (`triage_red_flags.py`)
  - Modality 1 (Symptoms): ML-1B 209-Disease Expanded Differential (`ml_expanded_differential.py`)
  - Modality 2 (Vitals): 7-Parameter RCP NEWS2 (`News2Input` -> `News2Result`)
  - Modality 3 (Labs): ML-2A ILPD Liver Panel + Acute Febrile Transaminitis OOD Guard (`ml_ilpd_liver_xgb.py`)
  - Modality 4 (Imaging): DL-2 Multi-Modality Imaging (Chest X-Ray 18, Skin Cancer 7, Brain MRI 4)
  - Modality 5 (Guidelines): Hybrid RAG over MedQuAD + WHO Common Diseases Fact Sheets (`rag_hybrid.py`)

Non-Negotiable Clinical Governance (`AGENTS.md`):
- Output is strictly "possible causes + urgency", NEVER a medical diagnosis.
- Patient-safe summary is strictly validated through `validate_no_prohibited_percentages()` (zero raw percentages).
- Urgency escalation is strictly monotonic: deterministic safety gates can ONLY escalate urgency, never downgrade it.
- Fail closed: HTTP 400 when no clinical modality is supplied; propagates HTTP 503 if any requested model/dataset is missing.
"""
from __future__ import annotations

import base64
import logging
from typing import Any, Dict, List, Literal, Optional, Set, Tuple

from fastapi import HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai.dl_medical_imaging import (
    MultiModalityImagingResult,
    analyze_medical_image_async,
)
from backend.app.ai.ml_expanded_differential import (
    ExpandedDifferentialOutput,
    predict_expanded_differential_async,
)
from backend.app.ai.ml_ilpd_liver_xgb import (
    ILPDFeatureInput,
    ML2AILPDOutput,
    predict_ilpd_liver_async,
)
from backend.app.ai.rag_hybrid import hybrid_rag_search
from backend.app.safety.news2_rcp import News2Input, News2Result, News2RiskBand, calculate_news2
from backend.app.safety.percentage_leakage_validator import validate_no_prohibited_percentages
from backend.app.safety.triage_red_flags import (
    check_symptom_red_flags,
    check_vitals_red_flags,
)

logger = logging.getLogger("ai_hms.ai.multimodal_fusion")

UnifiedUrgency = Literal[
    "EMERGENCY",
    "URGENT_ONCOLOGY_REFERRAL",
    "URGENT",
    "SOON",
    "ROUTINE",
]

_URGENCY_RANK: Dict[str, int] = {
    "ROUTINE": 0,
    "SOON": 1,
    "URGENT": 2,
    "URGENT_ONCOLOGY_REFERRAL": 3,
    "EMERGENCY": 4,
}

FUSION_DISCLAIMER = (
    "Multimodal clinical decision support — reports possible causes, cross-modal concordance, "
    "and clinical urgency ONLY. Never a confirmed medical diagnosis. Licensed physician evaluation required."
)

# Keywords linking hepatobiliary differential entries to ML-2A liver lab risk
_HEPATOBILIARY_KEYWORDS: Tuple[str, ...] = (
    "hepatitis",
    "jaundice",
    "cirrhosis",
    "cholestasis",
    "liver",
    "hepatic",
    "gallstone",
    "cholecystitis",
)


def _escalate_urgency(current: UnifiedUrgency, candidate: str) -> UnifiedUrgency:
    cand_norm = candidate.upper()
    if cand_norm not in _URGENCY_RANK:
        return current
    if _URGENCY_RANK[cand_norm] > _URGENCY_RANK[current]:
        return cand_norm  # type: ignore[return-value]
    return current


class MultimodalImagingInput(BaseModel):
    modality: Literal["chest_xray", "skin_cancer", "brain_mri"]
    image_base64: str = Field(..., min_length=1, description="Base64-encoded PNG/JPEG medical image")
    generate_heatmap: bool = Field(default=True)


class MultimodalFusionRequest(BaseModel):
    symptoms: List[str] = Field(default_factory=list, description="Structured or Hinglish symptom list")
    raw_text: Optional[str] = Field(default=None, description="Optional free-text chief complaint")
    vitals: Optional[News2Input] = Field(default=None, description="Optional 7-parameter RCP NEWS2 vitals")
    liver_labs: Optional[ILPDFeatureInput] = Field(default=None, description="Optional 10-feature ILPD liver panel")
    imaging: Optional[MultimodalImagingInput] = Field(default=None, description="Optional medical image payload")
    include_rag_guidelines: bool = Field(default=False, description="Optionally hydrate WHO/MedQuAD RAG citations")
    top_k: int = Field(default=5, ge=1, le=10)


class FusedPossibleCause(BaseModel):
    possible_cause: str
    icd10_code: str = "needs_human_source"
    urgency_tier: str
    supporting_modalities: List[str]
    concordance: Literal["MULTI_MODAL_CONCORDANT", "SINGLE_MODALITY"]
    clinician_fusion_score: float = Field(
        ..., description="Clinician-only cross-modal ranking score (0-1); never display to patients."
    )
    evidence_summary: str


class MultimodalFusionResponse(BaseModel):
    engine_id: str = "MEDISENSE_MULTIMODAL_CLINICAL_FUSION_V1"
    unified_urgency: UnifiedUrgency
    emergency_circuit_breaker_triggered: bool
    triggered_red_flags: List[str] = Field(default_factory=list)
    modalities_evaluated: List[str]
    fused_possible_causes: List[FusedPossibleCause]
    cross_modal_clinical_notes: List[str]
    recommended_clinical_action: str
    patient_safe_summary: str
    clinical_disclaimer: str = FUSION_DISCLAIMER
    # Structured clinician drill-down per modality
    news2_result: Optional[News2Result] = None
    symptom_differential: Optional[ExpandedDifferentialOutput] = None
    liver_panel_result: Optional[ML2AILPDOutput] = None
    imaging_result: Optional[MultiModalityImagingResult] = None
    rag_guidelines: List[Dict[str, Any]] = Field(default_factory=list)


def _build_patient_safe_fusion_summary(
    urgency: UnifiedUrgency,
    top_causes: List[FusedPossibleCause],
    emergency_triggered: bool,
) -> str:
    """Produces a strictly percentage-free patient-safe summary validated by CLIN-002."""
    if emergency_triggered or urgency == "EMERGENCY":
        summary = (
            "Urgent safety alert: critical symptoms or vital signs were detected. "
            "Please proceed immediately to the nearest Emergency Casualty Department "
            "or contact emergency medical services. This is not a confirmed diagnosis."
        )
    elif urgency == "URGENT_ONCOLOGY_REFERRAL":
        lead = top_causes[0].possible_cause if top_causes else "a high-priority screening finding"
        summary = (
            f"Combined clinical screening flagged a possible finding ({lead}) that requires "
            "prompt specialist review and confirmatory testing. This is not a confirmed diagnosis."
        )
    elif urgency == "URGENT":
        leads = ", ".join(c.possible_cause for c in top_causes[:2]) if top_causes else "possible acute causes"
        summary = (
            f"Combined clinical review identified possible causes ({leads}) requiring prompt "
            "physician evaluation. This is not a confirmed medical diagnosis."
        )
    else:
        leads = ", ".join(c.possible_cause for c in top_causes[:2]) if top_causes else "routine clinical findings"
        summary = (
            f"Combined clinical review noted possible causes ({leads}) with no immediate "
            "emergency warning signs detected. Please consult a physician for formal evaluation; "
            "this is not a confirmed diagnosis."
        )

    validate_no_prohibited_percentages(summary)
    return summary


def _recommended_action_for_urgency(urgency: UnifiedUrgency, imaging_res: Optional[MultiModalityImagingResult]) -> str:
    if urgency == "EMERGENCY":
        return "IMMEDIATE_EMERGENCY_ESCALATION: Transfer to Emergency Casualty / Rapid Response Team immediately."
    if urgency == "URGENT_ONCOLOGY_REFERRAL":
        if imaging_res and imaging_res.recommended_specialist_action:
            return imaging_res.recommended_specialist_action
        return "URGENT_ONCOLOGY_REFERRAL: Arrange prompt specialist oncology/radiology evaluation and biopsy."
    if urgency == "URGENT":
        return "PROMPT_PHYSICIAN_REVIEW: Prioritize same-day clinician assessment and confirmatory diagnostic workup."
    if urgency == "SOON":
        return "SCHEDULED_OPD_REVIEW: Arrange timely OPD consultation within 24-48 hours."
    return "ROUTINE_OPD_FOLLOWUP: Standard outpatient clinician review and symptom monitoring."


async def run_multimodal_clinical_fusion(
    req: MultimodalFusionRequest,
    db: Optional[AsyncSession] = None,
) -> MultimodalFusionResponse:
    """
    Executes cross-modal clinical fusion across all provided modalities:
    1. Enforces at least one modality is present (fail-closed HTTP 400).
    2. Runs deterministic Red-Flag + RCP NEWS2 safety layer first.
    3. Runs ML-1B (209-disease symptoms), ML-2A (ILPD liver labs enriched with vitals/symptoms
       for Acute Febrile OOD guarding), DL-2 (multi-modality medical imaging), and optional Hybrid RAG.
    4. Fuses evidence across modalities with transparent concordance links and monotonic urgency.
    """
    has_symptoms = bool(req.symptoms) or bool(req.raw_text and req.raw_text.strip())
    if not (has_symptoms or req.vitals or req.liver_labs or req.imaging):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="MULTIMODAL_INPUT_REQUIRED: Provide at least one clinical modality (symptoms/raw_text, vitals, liver_labs, or imaging).",
        )

    modalities_evaluated: List[str] = []
    cross_modal_notes: List[str] = []
    triggered_red_flags: List[str] = []
    unified_urgency: UnifiedUrgency = "ROUTINE"
    emergency_triggered = False

    # ------------------------------------------------------------------
    # 1. Deterministic Vitals (RCP NEWS2) & Symptom Red-Flag Safety Layer
    # ------------------------------------------------------------------
    news2_res: Optional[News2Result] = None
    if req.vitals is not None:
        news2_res = calculate_news2(req.vitals)
        modalities_evaluated.append("vitals_news2")
        vitals_flags = check_vitals_red_flags(vitals=req.vitals, precomputed_news2=news2_res)
        triggered_red_flags.extend(vitals_flags)

        if news2_res.risk_band == News2RiskBand.HIGH or vitals_flags:
            unified_urgency = _escalate_urgency(unified_urgency, "EMERGENCY")
            emergency_triggered = True
            cross_modal_notes.append(
                f"RCP NEWS2 score {news2_res.total_score} ({news2_res.risk_band.value}) escalated unified urgency to EMERGENCY."
            )
        elif news2_res.risk_band == News2RiskBand.MEDIUM:
            unified_urgency = _escalate_urgency(unified_urgency, "URGENT")
            cross_modal_notes.append(
                f"RCP NEWS2 score {news2_res.total_score} (MEDIUM) escalated unified urgency to URGENT."
            )
        elif news2_res.risk_band == News2RiskBand.LOW_MEDIUM:
            unified_urgency = _escalate_urgency(unified_urgency, "SOON")
            cross_modal_notes.append(
                f"RCP NEWS2 score {news2_res.total_score} (LOW_MEDIUM) flagged single-parameter monitoring."
            )

    if has_symptoms:
        sym_flags = check_symptom_red_flags(symptoms=req.symptoms, raw_text=req.raw_text)
        if sym_flags:
            triggered_red_flags.extend(sym_flags)
            unified_urgency = _escalate_urgency(unified_urgency, "EMERGENCY")
            emergency_triggered = True
            cross_modal_notes.append(
                f"Deterministic symptom red-flag circuit breaker triggered: {', '.join(sym_flags)}."
            )

    # ------------------------------------------------------------------
    # 2. Modality 1: Expanded 209-Disease Symptom Differential (ML-1B)
    # ------------------------------------------------------------------
    symptom_res: Optional[ExpandedDifferentialOutput] = None
    if has_symptoms:
        combined_symptoms = list(req.symptoms or [])
        if req.raw_text and req.raw_text.strip():
            combined_symptoms.append(req.raw_text.strip())
        symptom_res = await predict_expanded_differential_async(
            symptoms=combined_symptoms,
            top_k=req.top_k,
        )
        modalities_evaluated.append("symptoms_ml1b_209")
        for cand in symptom_res.possible_causes[:2]:
            if cand.urgency_tier in ("EMERGENCY", "URGENT"):
                unified_urgency = _escalate_urgency(unified_urgency, cand.urgency_tier)

    # ------------------------------------------------------------------
    # 3. Modality 3: ILPD Liver Labs (ML-2A) enriched with Vitals + Symptoms
    # ------------------------------------------------------------------
    liver_res: Optional[ML2AILPDOutput] = None
    if req.liver_labs is not None:
        # Cross-modal context injection: pass vitals temperature + active symptoms into ML-2A OOD Guard
        merged_symptoms = list(
            dict.fromkeys(
                [*(req.liver_labs.active_symptoms or []), *(req.symptoms or [])]
            )
        )
        merged_temp = req.liver_labs.temperature_c
        if merged_temp is None and req.vitals is not None:
            merged_temp = req.vitals.temperature
        merged_high_fever = req.liver_labs.high_fever or (
            merged_temp is not None and merged_temp >= 38.5
        )
        enriched_labs = req.liver_labs.model_copy(
            update={
                "active_symptoms": merged_symptoms,
                "temperature_c": merged_temp,
                "high_fever": merged_high_fever,
            }
        )
        liver_res = await predict_ilpd_liver_async(enriched_labs)
        modalities_evaluated.append("labs_ml2a_ilpd")

        if liver_res.is_ood_suppressed:
            cross_modal_notes.append(
                "Cross-modal OOD Guard: ML-2A chronic liver risk was suppressed because acute febrile / "
                f"thrombocytopenia context was detected ({', '.join(liver_res.ood_triggers) or 'febrile context'}); "
                "prioritize acute febrile illness workup (e.g., Dengue/Malaria/Typhoid)."
            )
        elif liver_res.risk_tier == "HIGH":
            unified_urgency = _escalate_urgency(unified_urgency, "URGENT")
            cross_modal_notes.append(
                "ML-2A ILPD hepatic panel flagged HIGH chronic/structural liver risk — linked with hepatobiliary differential."
            )

    # ------------------------------------------------------------------
    # 4. Modality 4: Multi-Modality Medical Imaging (DL-2)
    # ------------------------------------------------------------------
    imaging_res: Optional[MultiModalityImagingResult] = None
    if req.imaging is not None:
        try:
            raw_img_bytes = base64.b64decode(req.imaging.image_base64, validate=True)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="INVALID_IMAGE_BASE64: Could not decode base64 medical image payload.",
            ) from exc

        imaging_res = await analyze_medical_image_async(
            modality=req.imaging.modality,
            image_bytes=raw_img_bytes,
            generate_heatmap=req.imaging.generate_heatmap,
        )
        modalities_evaluated.append(f"imaging_{req.imaging.modality}")
        unified_urgency = _escalate_urgency(unified_urgency, imaging_res.urgency)
        if imaging_res.urgency == "EMERGENCY":
            emergency_triggered = True
        cross_modal_notes.append(
            f"DL-2 {req.imaging.modality} screening flagged '{imaging_res.possible_primary_finding}' "
            f"(urgency: {imaging_res.urgency})."
        )

    # ------------------------------------------------------------------
    # 5. Cross-Modal Candidate Fusion & Concordance Linking
    # ------------------------------------------------------------------
    fused_map: Dict[str, Dict[str, Any]] = {}

    if symptom_res is not None:
        for cand in symptom_res.possible_causes:
            key = cand.disease_name.strip().lower()
            fused_map[key] = {
                "possible_cause": cand.disease_name,
                "icd10_code": cand.icd10_code,
                "urgency_tier": cand.urgency_tier,
                "modalities": ["symptoms_ml1b_209"],
                "score": float(cand.idf_relevance_score),
                "evidence": [f"Symptoms matched: {', '.join(cand.matched_symptoms[:4])}"],
            }

    # Link ML-2A Liver Panel evidence
    if liver_res is not None and not liver_res.is_ood_suppressed and liver_res.risk_tier in ("HIGH", "MODERATE"):
        matched_hep = False
        for key, entry in fused_map.items():
            if any(kw in key for kw in _HEPATOBILIARY_KEYWORDS):
                entry["modalities"].append("labs_ml2a_ilpd")
                entry["score"] = min(1.0, entry["score"] + (0.20 if liver_res.risk_tier == "HIGH" else 0.10))
                entry["evidence"].append(f"ML-2A liver panel risk tier: {liver_res.risk_tier}")
                matched_hep = True
        if not matched_hep:
            fused_map["hepatobiliary_dysfunction"] = {
                "possible_cause": "Possible Hepatobiliary / Chronic Liver Dysfunction",
                "icd10_code": "needs_human_source",
                "urgency_tier": "URGENT" if liver_res.risk_tier == "HIGH" else "SOON",
                "modalities": ["labs_ml2a_ilpd"],
                "score": float(liver_res.chronic_liver_risk_probability or 0.5),
                "evidence": [f"ML-2A ILPD hepatic lab panel risk tier: {liver_res.risk_tier}"],
            }

    # Link DL-2 Medical Imaging evidence
    if imaging_res is not None:
        img_mod_tag = f"imaging_{imaging_res.modality}"
        significant_findings = [
            f for f in imaging_res.possible_findings
            if f.significance in ("HIGH", "MODERATE") and "no_tumor" not in f.raw_label.lower()
        ]
        if not significant_findings and imaging_res.possible_findings:
            significant_findings = imaging_res.possible_findings[:1]

        for img_f in significant_findings[:3]:
            raw_tokens = {tok for tok in img_f.raw_label.lower().replace("_", " ").split() if len(tok) >= 4}
            linked = False
            for key, entry in fused_map.items():
                if raw_tokens and any(tok in key for tok in raw_tokens):
                    if img_mod_tag not in entry["modalities"]:
                        entry["modalities"].append(img_mod_tag)
                    entry["score"] = min(1.0, entry["score"] + 0.25)
                    entry["evidence"].append(f"Imaging ({imaging_res.modality}) concordant: {img_f.finding}")
                    if _URGENCY_RANK.get(imaging_res.urgency, 0) > _URGENCY_RANK.get(entry["urgency_tier"], 0):
                        entry["urgency_tier"] = imaging_res.urgency
                    cross_modal_notes.append(
                        f"Multi-modal concordance: '{entry['possible_cause']}' supported by both symptoms and {imaging_res.modality}."
                    )
                    linked = True
            if not linked:
                img_key = f"img::{img_f.raw_label.lower()}"
                fused_map[img_key] = {
                    "possible_cause": img_f.finding,
                    "icd10_code": "needs_human_source",
                    "urgency_tier": imaging_res.urgency,
                    "modalities": [img_mod_tag],
                    "score": float(img_f.score),
                    "evidence": [f"Imaging ({imaging_res.modality}) finding: {img_f.finding} ({img_f.significance})"],
                }

    # Sort fused causes: multi-modal concordant first, then score descending
    ranked_entries = sorted(
        fused_map.values(),
        key=lambda e: (len(e["modalities"]) > 1, e["score"]),
        reverse=True,
    )

    fused_causes: List[FusedPossibleCause] = [
        FusedPossibleCause(
            possible_cause=e["possible_cause"],
            icd10_code=e["icd10_code"],
            urgency_tier=e["urgency_tier"],
            supporting_modalities=e["modalities"],
            concordance="MULTI_MODAL_CONCORDANT" if len(e["modalities"]) > 1 else "SINGLE_MODALITY",
            clinician_fusion_score=round(float(e["score"]), 4),
            evidence_summary=" | ".join(e["evidence"]),
        )
        for e in ranked_entries[: req.top_k]
    ]

    # ------------------------------------------------------------------
    # 6. Optional Hybrid RAG Clinical Guideline Hydration (WHO + MedQuAD)
    # ------------------------------------------------------------------
    rag_guidelines: List[Dict[str, Any]] = []
    if req.include_rag_guidelines and fused_causes:
        rag_query = " ".join(c.possible_cause for c in fused_causes[:2])
        rag_resp = await hybrid_rag_search(query=rag_query, top_k=3, db=db)
        if rag_resp.rag_status == "AVAILABLE":
            modalities_evaluated.append("rag_who_medquad")
            rag_guidelines = [
                {
                    "citation_code": c.citation_code,
                    "source": c.source,
                    "focus": c.focus,
                    "question": c.question,
                    "excerpt": c.excerpt[:400],
                }
                for c in rag_resp.top_k_results
            ]

    patient_safe = _build_patient_safe_fusion_summary(
        urgency=unified_urgency,
        top_causes=fused_causes,
        emergency_triggered=emergency_triggered,
    )

    return MultimodalFusionResponse(
        unified_urgency=unified_urgency,
        emergency_circuit_breaker_triggered=emergency_triggered,
        triggered_red_flags=list(dict.fromkeys(triggered_red_flags)),
        modalities_evaluated=modalities_evaluated,
        fused_possible_causes=fused_causes,
        cross_modal_clinical_notes=cross_modal_notes,
        recommended_clinical_action=_recommended_action_for_urgency(unified_urgency, imaging_res),
        patient_safe_summary=patient_safe,
        news2_result=news2_res,
        symptom_differential=symptom_res,
        liver_panel_result=liver_res,
        imaging_result=imaging_res,
        rag_guidelines=rag_guidelines,
    )
