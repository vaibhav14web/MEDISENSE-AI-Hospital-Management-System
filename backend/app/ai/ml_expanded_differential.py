"""
backend/app/ai/ml_expanded_differential.py
Expanded Multi-Source Clinical Differential Engine (190+ Diseases).

Integrates THREE verified public clinical datasets without fabricating any medical facts:
  1. DDXPlus (NeurIPS 2022, Mila / ServiceNow, CC-BY 4.0) — 49 clinical pathologies
     with official ICD-10 codes, clinical severity tiers (1-5), and 223 clinical evidences.
  2. Columbia University DBMI Disease-Symptom Knowledge Base (Wang et al., JAMIA) —
     134 real NewYork-Presbyterian Hospital EHR diseases with UMLS CUIs and 405 UMLS symptoms.
  3. MediSense ML-1 Infectious & OPD Taxonomy (Kaggle 41 classes) — Indian-relevant
     infectious/OPD conditions (Dengue, Malaria, Typhoid, Gastroenteritis, etc.).

Governance (`AGENTS.md`):
- Output is strictly "possible causes + urgency", never a medical diagnosis.
- Fail-closed: if public dataset JSON files are missing or corrupt, raises HTTP 503.
- Never invents medical facts or prevalence numbers: missing codes/severities are
  explicitly reported as "needs_human_source".
- Uses IDF-weighted symptom matching to eliminate short-prototype class-size bias.
"""
from __future__ import annotations

import json
import logging
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Sequence, Set, Tuple

from fastapi import HTTPException, status
from pydantic import BaseModel, Field

from backend.app.ai.job_manager import run_in_cpu_pool
from backend.app.ai.ml_symptom_postprocessor import format_disease_display_name
from backend.app.ai.ml_symptom_xgb import DISEASE_CLASSES_41
from backend.app.ai.symptom_vocab import normalize_input_text

logger = logging.getLogger(__name__)

EXPANDED_DATA_UNAVAILABLE_MSG = (
    "Expanded clinical disease-symptom datasets (DDXPlus / Columbia DBMI) are missing or unreadable."
)


class ExpandedDatasetUnavailableError(HTTPException):
    def __init__(self, detail: str = EXPANDED_DATA_UNAVAILABLE_MSG):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )


class ExpandedDiseaseCandidate(BaseModel):
    disease_name: str
    icd10_code: str = "needs_human_source"
    umls_cui: str = "needs_human_source"
    urgency_tier: Literal["EMERGENCY", "URGENT", "ROUTINE", "needs_human_source"]
    match_strength: Literal["HIGH", "MODERATE", "LOW"]
    idf_relevance_score: float = Field(description="Clinician-only IDF-weighted match score (0-1)")
    matched_symptoms: List[str]
    discriminating_followup_symptoms: List[str] = Field(default_factory=list)
    data_sources: List[str]


class ExpandedDifferentialOutput(BaseModel):
    engine_id: str = "ML-1B_EXPANDED_MULTI_DATASET_DIFFERENTIAL"
    catalog_disease_count: int
    dataset_sources: List[str]
    normalized_input_symptoms: List[str]
    insufficient_symptom_context: bool
    specificity_warning: Optional[str] = None
    possible_causes: List[ExpandedDiseaseCandidate]
    clinical_disclaimer: str = (
        "Possible causes + urgency ranked from public clinical knowledge bases (DDXPlus, Columbia DBMI, "
        "and ML-1 catalog) for clinician review only — never a standalone medical diagnosis."
    )


# Concise canonical token normalization so English lay terms, Hinglish, DDXPlus questions,
# Columbia UMLS labels, and ML-1 snake_case features align deterministically.
_SYMPTOM_CANONICAL_PATTERNS: List[Tuple[str, str]] = [
    (r"\b(bukhar|bukhaar|tez bukhar|halka bukhar|high fever|mild fever|pyrexia|fever|temperature)\b", "fever"),
    (r"\b(khansi|khaansi|dry cough|wet cough|productive cough|cough|coughing)\b", "cough"),
    (r"\b(dast|patla dast|pet kharab|loose motions|loose stool|watery stool|diarrhoea|diarrhea)\b", "diarrhea"),
    (r"\b(ulti|vomit|vomiting|throwing up|emesis)\b", "vomiting"),
    (r"\b(ji machlana|jee machlana|matli|nausea|feeling sick)\b", "nausea"),
    (r"\b(seene me dard|chhati me dard|chest pain|pain chest|chest tightness|pressure chest)\b", "chest_pain"),
    (r"\b(saans phoolna|sans phulna|shortness of breath|short of breath|dyspnea|breathlessness|difficulty breathing|trouble breathing)\b", "dyspnea"),
    (r"\b(sar dard|sardard|sir dard|sirdard|headache|cephalalgia)\b", "headache"),
    (r"\b(pet dard|petdard|pet me dard|abdominal pain|pain abdominal|belly pain|stomach pain|stomach ache)\b", "abdominal_pain"),
    (r"\b(gala kharab|gale me dard|sore throat|throat irritation|pain throat|pharyngitis)\b", "sore_throat"),
    (r"\b(runny nose|running nose|rhinorrhea|nasal discharge|cold|zukam|sardi)\b", "rhinorrhea"),
    (r"\b(nasal congestion|blocked nose|stuffy nose|congestion)\b", "nasal_congestion"),
    (r"\b(sneezing|continuous sneezing)\b", "sneezing"),
    (r"\b(badan dard|sharir dard|body aches|body ache|muscle pain|muscle aches|myalgia)\b", "myalgia"),
    (r"\b(jodo me dard|joint pain|arthralgia|aching joints)\b", "arthralgia"),
    (r"\b(thakan|thakawat|kamzori|kamjori|fatigue|asthenia|weakness|lethargy|malaise)\b", "fatigue"),
    (r"\b(chakkar|chakar|dizziness|vertigo|lightheaded|lightheadedness)\b", "dizziness"),
    (r"\b(thand lagna|kapkapi|shivering|chills|chill|rigor)\b", "chills"),
    (r"\b(sweating|diaphoresis|night sweat|sweat)\b", "sweating"),
    (r"\b(khujli|kharish|itching|itchy skin|pruritus)\b", "pruritus"),
    (r"\b(skin rash|rash|lesion|erythema|red spots)\b", "rash"),
    (r"\b(peeliya|piliya|jaundice|yellowish skin|yellowing of eyes|yellow eyes|icterus)\b", "jaundice"),
    (r"\b(wheezing|wheeze)\b", "wheezing"),
    (r"\b(palpitations|palpitation|fast heart rate|tachycardia|heart racing)\b", "palpitations"),
    (r"\b(ear pain|earache|otalgia|pain ear)\b", "ear_pain"),
    (r"\b(burning micturition|dysuria|painful urination|burning urination)\b", "dysuria"),
    (r"\b(polyuria|frequent urination|urinary frequency)\b", "polyuria"),
    (r"\b(hemoptysis|blood in sputum|coughing blood)\b", "hemoptysis"),
    (r"\b(sputum|phlegm|mucoid sputum|rusty sputum)\b", "sputum"),
    (r"\b(swelling|edema|swollen legs|ankle swelling)\b", "edema"),
    (r"\b(dehydration|sunken eyes|dry mouth)\b", "dehydration"),
    (r"\b(pallor|pale skin|pale)\b", "pallor"),
    (r"\b(weight loss|unintentional weight loss)\b", "weight_loss"),
    (r"\b(constipation)\b", "constipation"),
    (r"\b(heartburn|acidity|indigestion|acid reflux)\b", "heartburn"),
    (r"\b(syncope|fainting|loss of consciousness|behosh)\b", "syncope"),
    (r"\b(confusion|altered sensorium|disorientation)\b", "confusion"),
    (r"\b(stiff neck|neck stiffness|neck pain)\b", "neck_stiffness"),
    (r"\b(photophobia|light sensitivity|visual disturbances|blurred vision)\b", "visual_disturbance"),
    (r"\b(pain behind the eyes|retro orbital pain)\b", "retro_orbital_pain"),
    (r"\b(dark urine|yellow urine)\b", "dark_urine"),
    (r"\b(loss of appetite|anorexia|decreased appetite)\b", "anorexia"),
    (r"\b(back pain|flank pain|low back pain)\b", "back_pain"),
    (r"\b(anxiety|nervousness|restlessness)\b", "anxiety"),
    (r"\b(depression|sadness|mood depressed|suicidal)\b", "depressed_mood"),
    (r"\b(bloody stool|hematochezia|melena|stool blood)\b", "bloody_stool"),
    (r"\b(hoarseness|hoarse|loss of voice|tone of your voice|aphonia)\b", "hoarseness"),
    (r"\b(loss of smell|anosmia)\b", "anosmia"),
    (r"\b(swelled lymph nodes|lymphadenopathy|swollen glands)\b", "lymphadenopathy"),
]
_COMPILED_CANONICAL_PATTERNS = [(re.compile(pat, re.IGNORECASE), tok) for pat, tok in _SYMPTOM_CANONICAL_PATTERNS]


def canonicalize_symptom_phrase(text: str) -> List[str]:
    """Extracts canonical symptom tokens from a free-text phrase, UMLS label, or DDXPlus question."""
    norm = normalize_input_text(text)
    if not norm:
        return []
    found: List[str] = []
    for regex, tok in _COMPILED_CANONICAL_PATTERNS:
        if regex.search(norm) and tok not in found:
            found.append(tok)
    if not found:
        # Preserve clean normalized phrase (for specific UMLS terms like "orthopnea", "stridor", "tremor")
        slug = norm.replace(" ", "_")
        if len(slug) >= 3:
            found.append(slug)
    return found


def _ddxplus_severity_to_urgency(severity: Optional[int]) -> Literal["EMERGENCY", "URGENT", "ROUTINE", "needs_human_source"]:
    """Maps DDXPlus severity (1 = most severe/emergency .. 5 = mild) deterministically."""
    if severity is None:
        return "needs_human_source"
    if severity <= 2:
        return "EMERGENCY"
    if severity == 3:
        return "URGENT"
    return "ROUTINE"


class _UnifiedDiseaseRecord:
    __slots__ = ("disease_name", "icd10_code", "umls_cui", "urgency_tier", "symptoms", "sources")

    def __init__(
        self,
        disease_name: str,
        icd10_code: str = "needs_human_source",
        umls_cui: str = "needs_human_source",
        urgency_tier: Literal["EMERGENCY", "URGENT", "ROUTINE", "needs_human_source"] = "needs_human_source",
    ) -> None:
        self.disease_name = disease_name
        self.icd10_code = icd10_code
        self.umls_cui = umls_cui
        self.urgency_tier = urgency_tier
        self.symptoms: Set[str] = set()
        self.sources: List[str] = []


class ExpandedDifferentialEngine:
    """
    Fail-closed multi-dataset clinical differential engine backed by DDXPlus (49 pathologies),
    Columbia DBMI NYP EHR (134 diseases), and ML-1 Indian OPD catalog (41 diseases).
    """

    def __init__(self, data_dir: Optional[Path] = None) -> None:
        self._explicit_dir = data_dir
        self._records: List[_UnifiedDiseaseRecord] = []
        self._idf: Dict[str, float] = {}
        self._loaded = False

    def _resolve_data_dir(self) -> Path:
        if self._explicit_dir is not None:
            return self._explicit_dir
        candidates = [
            Path("data/public_datasets"),
            Path(__file__).resolve().parents[3] / "data" / "public_datasets",
        ]
        for c in candidates:
            if c.exists() and c.is_dir():
                return c
        return candidates[0]

    def ensure_loaded(self) -> None:
        if self._loaded:
            return

        data_dir = self._resolve_data_dir()
        ddx_cond_path = data_dir / "ddxplus_release_conditions.json"
        ddx_ev_path = data_dir / "ddxplus_release_evidences.json"
        col_path = data_dir / "columbia_dbmi_disease_symptoms.json"

        for req_path in (ddx_cond_path, ddx_ev_path, col_path):
            if not req_path.exists() or not req_path.is_file() or req_path.stat().st_size == 0:
                logger.error("Expanded dataset artifact missing: %s; failing closed.", req_path)
                raise ExpandedDatasetUnavailableError(
                    f"{EXPANDED_DATA_UNAVAILABLE_MSG} Missing: {req_path.name}"
                )

        try:
            ddx_cond = json.loads(ddx_cond_path.read_text(encoding="utf-8"))
            ddx_ev = json.loads(ddx_ev_path.read_text(encoding="utf-8"))
            col_records = json.loads(col_path.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.error("Failed reading expanded clinical datasets: %s", exc)
            raise ExpandedDatasetUnavailableError(
                f"{EXPANDED_DATA_UNAVAILABLE_MSG} ({type(exc).__name__})"
            ) from exc

        merged: Dict[str, _UnifiedDiseaseRecord] = {}

        def _get_or_create(
            name: str,
            icd10: str = "needs_human_source",
            umls: str = "needs_human_source",
            urgency: Literal["EMERGENCY", "URGENT", "ROUTINE", "needs_human_source"] = "needs_human_source",
            source: str = "",
        ) -> _UnifiedDiseaseRecord:
            key = normalize_input_text(name)
            rec = merged.get(key)
            if rec is None:
                rec = _UnifiedDiseaseRecord(
                    disease_name=name,
                    icd10_code=icd10,
                    umls_cui=umls,
                    urgency_tier=urgency,
                )
                merged[key] = rec
            else:
                if rec.icd10_code == "needs_human_source" and icd10 != "needs_human_source":
                    rec.icd10_code = icd10
                if rec.umls_cui == "needs_human_source" and umls != "needs_human_source":
                    rec.umls_cui = umls
                if rec.urgency_tier == "needs_human_source" and urgency != "needs_human_source":
                    rec.urgency_tier = urgency
            if source and source not in rec.sources:
                rec.sources.append(source)
            return rec

        # 1. Load DDXPlus (49 pathologies)
        ev_text_map: Dict[str, str] = {}
        for ev_code, ev_obj in ddx_ev.items():
            q_en = ev_obj.get("question_en") or ev_obj.get("name") or ""
            ev_text_map[ev_code] = q_en

        for _, cond_obj in ddx_cond.items():
            eng_name = cond_obj.get("cond-name-eng") or cond_obj.get("condition_name") or ""
            if not eng_name:
                continue
            icd10 = cond_obj.get("icd10-id") or "needs_human_source"
            sev = cond_obj.get("severity")
            rec = _get_or_create(
                name=eng_name,
                icd10=str(icd10),
                urgency=_ddxplus_severity_to_urgency(int(sev) if sev is not None else None),
                source="DDXPlus (NeurIPS 2022, CC-BY 4.0)",
            )
            for ev_code in (cond_obj.get("symptoms") or {}).keys():
                q_text = ev_text_map.get(ev_code, "")
                for tok in canonicalize_symptom_phrase(q_text):
                    rec.symptoms.add(tok)

        # 2. Load Columbia University DBMI (134 real NYP EHR diseases)
        for item in col_records:
            raw_name = (item.get("disease_name") or "").strip()
            if not raw_name:
                continue
            display = raw_name.title()
            cui = item.get("umls_cui") or "needs_human_source"
            rec = _get_or_create(
                name=display,
                umls=str(cui),
                source="Columbia University DBMI (NYP EHR)",
            )
            for s in item.get("symptoms") or []:
                lbl = s.get("label") or ""
                for tok in canonicalize_symptom_phrase(lbl):
                    rec.symptoms.add(tok)

        # 3. Load ML-1 41 Indian OPD/Infectious classes
        for raw_disease, icd10, proto_syms in DISEASE_CLASSES_41:
            clean_name = format_disease_display_name(raw_disease)
            rec = _get_or_create(
                name=clean_name,
                icd10=icd10,
                source="MediSense ML-1 Catalog (41 OPD/Infectious)",
            )
            for sym in proto_syms:
                for tok in canonicalize_symptom_phrase(sym):
                    rec.symptoms.add(tok)

        self._records = [r for r in merged.values() if r.symptoms]

        # Compute IDF weights across all unified diseases to prevent generic-symptom saturation
        n_docs = len(self._records)
        doc_freq: Dict[str, int] = {}
        for rec in self._records:
            for s in rec.symptoms:
                doc_freq[s] = doc_freq.get(s, 0) + 1
        self._idf = {
            s: math.log((n_docs + 1.0) / (df + 1.0)) + 1.0
            for s, df in doc_freq.items()
        }
        self._loaded = True
        logger.info(
            "Loaded ExpandedDifferentialEngine with %d distinct clinical conditions across 3 public datasets.",
            len(self._records),
        )

    def predict_sync(self, symptoms: Sequence[str], top_k: int = 5) -> ExpandedDifferentialOutput:
        self.ensure_loaded()

        query_tokens: List[str] = []
        for raw in symptoms:
            if not isinstance(raw, str) or not raw.strip():
                continue
            for tok in canonicalize_symptom_phrase(raw):
                if tok not in query_tokens:
                    query_tokens.append(tok)

        query_set = set(query_tokens)
        insufficient = len(query_set) < 2
        spec_warning = (
            "Fewer than 2 distinct clinical symptoms provided; results are low-specificity possible causes requiring full history."
            if insufficient
            else None
        )

        if not query_set:
            return ExpandedDifferentialOutput(
                catalog_disease_count=len(self._records),
                dataset_sources=[
                    "DDXPlus (NeurIPS 2022, CC-BY 4.0)",
                    "Columbia University DBMI (NYP EHR)",
                    "MediSense ML-1 Catalog (41 OPD/Infectious)",
                ],
                normalized_input_symptoms=[],
                insufficient_symptom_context=True,
                specificity_warning=spec_warning,
                possible_causes=[],
            )

        query_idf_sum = sum(self._idf.get(t, 1.0) for t in query_set)
        scored: List[Tuple[float, _UnifiedDiseaseRecord, List[str]]] = []

        for rec in self._records:
            overlap = query_set & rec.symptoms
            if not overlap:
                continue
            overlap_idf = sum(self._idf.get(t, 1.0) for t in overlap)
            rec_idf_sum = sum(self._idf.get(t, 1.0) for t in rec.symptoms)

            # Balanced IDF-weighted F1-like harmonic mean of query coverage & disease coverage
            # Prevents 3-symptom classes from dominating 12-symptom classes while rewarding exact overlap
            q_cov = overlap_idf / max(query_idf_sum, 1e-6)
            d_cov = overlap_idf / max(rec_idf_sum, 1e-6)
            score = (0.70 * q_cov) + (0.30 * d_cov)
            scored.append((score, rec, sorted(overlap)))

        scored.sort(key=lambda x: (-x[0], -len(x[2]), x[1].disease_name))
        top_slice = scored[: max(1, min(top_k, 15))]

        candidates: List[ExpandedDiseaseCandidate] = []
        for score, rec, matched in top_slice:
            # Top discriminating unreported symptoms from this candidate
            unreported = sorted(
                (rec.symptoms - query_set),
                key=lambda s: -self._idf.get(s, 1.0),
            )[:4]
            strength: Literal["HIGH", "MODERATE", "LOW"] = (
                "HIGH" if score >= 0.60 and len(matched) >= 3 else ("MODERATE" if score >= 0.35 else "LOW")
            )
            candidates.append(
                ExpandedDiseaseCandidate(
                    disease_name=rec.disease_name,
                    icd10_code=rec.icd10_code,
                    umls_cui=rec.umls_cui,
                    urgency_tier=rec.urgency_tier,
                    match_strength=strength,
                    idf_relevance_score=round(min(1.0, score), 4),
                    matched_symptoms=matched,
                    discriminating_followup_symptoms=unreported,
                    data_sources=list(rec.sources),
                )
            )

        return ExpandedDifferentialOutput(
            catalog_disease_count=len(self._records),
            dataset_sources=[
                "DDXPlus (NeurIPS 2022, CC-BY 4.0)",
                "Columbia University DBMI (NYP EHR)",
                "MediSense ML-1 Catalog (41 OPD/Infectious)",
            ],
            normalized_input_symptoms=query_tokens,
            insufficient_symptom_context=insufficient,
            specificity_warning=spec_warning,
            possible_causes=candidates,
        )


expanded_differential_engine = ExpandedDifferentialEngine()


async def predict_expanded_differential_async(
    symptoms: Sequence[str],
    top_k: int = 5,
) -> ExpandedDifferentialOutput:
    return await run_in_cpu_pool(
        expanded_differential_engine.predict_sync,
        symptoms=list(symptoms),
        top_k=top_k,
    )
