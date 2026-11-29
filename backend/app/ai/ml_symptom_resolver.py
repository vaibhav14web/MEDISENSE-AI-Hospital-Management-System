"""
backend/app/ai/ml_symptom_resolver.py
Deterministic Symptom Vocabulary Bridge & Low-Specificity Guard for ML-1.

Bridges free-text English lay terms, US/UK spelling variants, and Hindi/Hinglish
phrases via `backend.app.ai.symptom_vocab` (pinned HPO v2026-09-01) into the
canonical 132-feature ML-1 XGBoost catalog (`SYMPTOM_CATALOG_132`).

Governance & Safety Rules:
- Fail-closed: propagates `VocabularyUnavailableError` (HTTP 503) if `hp.json`
  or `symptom_features.json` is missing. Never fabricates HPO IDs.
- Never modifies existing safety gates.
- Flags single-symptom / low-specificity inputs (`matched_count < 2`) so callers
  clearly frame outputs as possible causes requiring follow-up history, never a
  definitive diagnosis.
"""
from __future__ import annotations

from dataclasses import dataclass
import logging
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from backend.app.ai.symptom_vocab import (
    SymptomNormalizationEngine,
    get_engine,
    normalize_input_text,
)

logger = logging.getLogger(__name__)

# Minimum distinct matched catalog symptoms required before ML-1 differential
# has reasonable clinical specificity (fewer than 2 is flagged low-specificity).
MIN_SPECIFIC_SYMPTOM_COUNT: int = 2

LOW_SPECIFICITY_WARNING_MESSAGE: str = (
    "Insufficient symptom specificity (fewer than 2 distinct clinical symptoms matched). "
    "Top candidates represent non-diagnostic statistical associations from a narrow symptom set; "
    "collect additional symptom duration, severity, and associated signs before clinical interpretation."
)

# Deterministic spelling / lay-term bridge to canonical ML-1 SYMPTOM_CATALOG_132 keys.
# Only maps unambiguous lexical/spelling equivalents where Kaggle's 132-feature name
# uses UK spelling, underscore-qualifier conventions, or specific dataset phrasing.
DIRECT_LEXICAL_TO_ML1_MAP: Dict[str, Tuple[str, str]] = {
    # Fever variants (Kaggle splits fever into high_fever / mild_fever)
    "fever": ("high_fever", "lexical_bridge_fever"),
    "high fever": ("high_fever", "lexical_bridge_fever"),
    "high temperature": ("high_fever", "lexical_bridge_fever"),
    "pyrexia": ("high_fever", "lexical_bridge_fever"),
    "bukhar": ("high_fever", "hinglish_bridge_fever"),
    "bukhaar": ("high_fever", "hinglish_bridge_fever"),
    "tez bukhar": ("high_fever", "hinglish_bridge_fever"),
    "mild fever": ("mild_fever", "lexical_bridge_fever"),
    "low grade fever": ("mild_fever", "lexical_bridge_fever"),
    "halka bukhar": ("mild_fever", "hinglish_bridge_fever"),
    # US -> UK spelling & gastrointestinal
    "diarrhea": ("diarrhoea", "us_uk_spelling_bridge"),
    "watery diarrhea": ("diarrhoea", "us_uk_spelling_bridge"),
    "acute diarrhea": ("diarrhoea", "us_uk_spelling_bridge"),
    "loose motions": ("diarrhoea", "lay_term_bridge"),
    "loose stool": ("diarrhoea", "lay_term_bridge"),
    "watery stool": ("diarrhoea", "lay_term_bridge"),
    "dast": ("diarrhoea", "hinglish_bridge"),
    "patla dast": ("diarrhoea", "hinglish_bridge"),
    "pet kharab": ("diarrhoea", "hinglish_bridge"),
    # Upper respiratory / cold
    "sore throat": ("throat_irritation", "lay_term_bridge"),
    "throat pain": ("throat_irritation", "lay_term_bridge"),
    "gala kharab": ("throat_irritation", "hinglish_bridge"),
    "gale me dard": ("throat_irritation", "hinglish_bridge"),
    "gale me kharash": ("throat_irritation", "hinglish_bridge"),
    "rhinorrhea": ("runny_nose", "clinical_synonym_bridge"),
    "running nose": ("runny_nose", "lay_term_bridge"),
    "runny nose": ("runny_nose", "lay_term_bridge"),
    "nasal congestion": ("congestion", "lay_term_bridge"),
    "blocked nose": ("congestion", "lay_term_bridge"),
    "stuffy nose": ("congestion", "lay_term_bridge"),
    "sneezing": ("continuous_sneezing", "lay_term_bridge"),
    "cold": ("runny_nose", "lay_term_bridge"),
    "sardi": ("runny_nose", "hinglish_bridge"),
    "zukam": ("runny_nose", "hinglish_bridge"),
    "zukaam": ("runny_nose", "hinglish_bridge"),
    "dry cough": ("cough", "lay_term_bridge"),
    "productive cough": ("phlegm", "lay_term_bridge"),
    "wet cough": ("phlegm", "lay_term_bridge"),
    "balgam": ("phlegm", "hinglish_bridge"),
    # Musculoskeletal / constitutional
    "myalgia": ("muscle_pain", "clinical_synonym_bridge"),
    "body ache": ("muscle_pain", "lay_term_bridge"),
    "body aches": ("muscle_pain", "lay_term_bridge"),
    "muscle aches": ("muscle_pain", "lay_term_bridge"),
    "badan dard": ("muscle_pain", "hinglish_bridge"),
    "arthralgia": ("joint_pain", "clinical_synonym_bridge"),
    "aching joints": ("joint_pain", "lay_term_bridge"),
    # Cardiorespiratory & neuro
    "dyspnea": ("breathlessness", "clinical_synonym_bridge"),
    "shortness of breath": ("breathlessness", "lay_term_bridge"),
    "short of breath": ("breathlessness", "lay_term_bridge"),
    "trouble breathing": ("breathlessness", "lay_term_bridge"),
    "difficulty breathing": ("breathlessness", "lay_term_bridge"),
    # Dermatologic / hepatic
    "pruritus": ("itching", "clinical_synonym_bridge"),
    "itchy skin": ("itching", "lay_term_bridge"),
    "rash": ("skin_rash", "lay_term_bridge"),
    "jaundice": ("yellowish_skin", "clinical_synonym_bridge"),
    "yellow eyes": ("yellowing_of_eyes", "lay_term_bridge"),
    "yellow skin": ("yellowish_skin", "lay_term_bridge"),
}

# Standard HPO label (lowercase) -> preferred canonical ML-1 catalog key
HPO_LABEL_TO_ML1_FEATURE: Dict[str, str] = {
    "fever": "high_fever",
    "cough": "cough",
    "headache": "headache",
    "vomiting": "vomiting",
    "nausea": "nausea",
    "diarrhea": "diarrhoea",
    "abdominal pain": "abdominal_pain",
    "rhinorrhea": "runny_nose",
    "dyspnea": "breathlessness",
    "myalgia": "muscle_pain",
    "arthralgia": "joint_pain",
    "joint pain": "joint_pain",
    "pruritus": "itching",
    "jaundice": "yellowish_skin",
    "fatigue": "fatigue",
    "dizziness": "dizziness",
    "chest pain": "chest_pain",
    "shivering": "shivering",
    "sore throat": "throat_irritation",
    "dehydration": "dehydration",
    "constipation": "constipation",
    "weight loss": "weight_loss",
    "weight gain": "weight_gain",
    "anxiety": "anxiety",
    "depression": "depression",
    "palpitations": "palpitations",
    "polyuria": "polyuria",
    "skin rash": "skin_rash",
    "back pain": "back_pain",
    "neck pain": "neck_pain",
    "chills": "chills",
    "lethargy": "lethargy",
    "malaise": "malaise",
    "sweating": "sweating",
}


@dataclass(frozen=True)
class SymptomResolutionTrace:
    raw_input: str
    resolved_catalog_feature: str
    resolution_method: str
    hpo_concept_id: Optional[str] = None
    hpo_standard_name: Optional[str] = None
    confidence: str = "high"


@dataclass(frozen=True)
class SymptomResolutionResult:
    matched_features: List[str]
    unrecognized_inputs: List[str]
    resolution_traces: List[SymptomResolutionTrace]
    insufficient_symptom_context: bool
    specificity_warning: Optional[str]


def _build_hpo_to_catalog_index(
    engine: SymptomNormalizationEngine,
    catalog_set: set[str],
) -> Dict[str, str]:
    """
    Builds a deterministic reverse index: HPO concept_id -> canonical ML-1 feature.
    Uses `engine._feature_mappings` generated programmatically from hp.json.
    """
    reverse_idx: Dict[str, str] = {}
    for feat in engine.features_132:
        if feat not in catalog_set:
            continue
        mapping = engine._feature_mappings.get(feat)
        if mapping:
            cid = mapping[0]
            if cid not in reverse_idx:
                reverse_idx[cid] = feat
    return reverse_idx


def resolve_symptoms_for_ml1(
    raw_symptoms: Sequence[str],
    catalog_index_map: Dict[str, int],
    engine: Optional[SymptomNormalizationEngine] = None,
) -> SymptomResolutionResult:
    """
    Resolves raw symptom inputs into canonical `SYMPTOM_CATALOG_132` feature keys.

    Resolution order per input:
      1. Direct exact match against `catalog_index_map` (after whitespace/underscore norm).
      2. Deterministic lexical/spelling bridge (`DIRECT_LEXICAL_TO_ML1_MAP`).
      3. Programmatic HPO ontology + Hinglish/English synonym resolution via `symptom_vocab`,
         bridging matched HPO concept IDs or standard names back to `SYMPTOM_CATALOG_132`.

    Fail-closed: if `symptom_vocab.get_engine()` fails because `hp.json` or
    `symptom_features.json` is missing, `VocabularyUnavailableError` (HTTP 503)
    propagates without silent fallback.
    """
    vocab_engine = engine if engine is not None else get_engine()
    catalog_set = set(catalog_index_map.keys())
    hpo_to_catalog = _build_hpo_to_catalog_index(vocab_engine, catalog_set)

    matched_features: List[str] = []
    unrecognized_inputs: List[str] = []
    traces: List[SymptomResolutionTrace] = []

    def _record_match(
        raw_val: str,
        feat: str,
        method: str,
        hpo_cid: Optional[str] = None,
        hpo_name: Optional[str] = None,
        confidence: str = "high",
    ) -> None:
        if feat not in matched_features:
            matched_features.append(feat)
        traces.append(
            SymptomResolutionTrace(
                raw_input=raw_val,
                resolved_catalog_feature=feat,
                resolution_method=method,
                hpo_concept_id=hpo_cid,
                hpo_standard_name=hpo_name,
                confidence=confidence,
            )
        )

    for raw_sym in raw_symptoms:
        if not isinstance(raw_sym, str) or not raw_sym.strip():
            continue

        direct_key = raw_sym.strip().lower().replace(" ", "_")
        if direct_key in catalog_set:
            mapping = vocab_engine._feature_mappings.get(direct_key)
            _record_match(
                raw_val=raw_sym,
                feat=direct_key,
                method="exact_catalog",
                hpo_cid=mapping[0] if mapping else None,
                hpo_name=mapping[1] if mapping else None,
                confidence="high",
            )
            continue

        norm_phrase = normalize_input_text(raw_sym)
        if not norm_phrase:
            unrecognized_inputs.append(raw_sym)
            continue

        # Step 2: Check direct lexical/spelling bridge
        if norm_phrase in DIRECT_LEXICAL_TO_ML1_MAP:
            target_feat, method = DIRECT_LEXICAL_TO_ML1_MAP[norm_phrase]
            if target_feat in catalog_set:
                vocab_hits = vocab_engine.normalize_with_details(raw_sym)
                first_hit = vocab_hits[0] if vocab_hits else None
                conf = first_hit.confidence if first_hit else (
                    "low" if "hinglish" in method else "high"
                )
                _record_match(
                    raw_val=raw_sym,
                    feat=target_feat,
                    method=method,
                    hpo_cid=first_hit.concept_id if first_hit else None,
                    hpo_name=first_hit.standard_name if first_hit else None,
                    confidence=conf,
                )
                continue

        # Step 3: Programmatic HPO + Hinglish/lay synonym resolution via symptom_vocab
        vocab_hits = vocab_engine.normalize_with_details(raw_sym)
        resolved_any = False
        for hit in vocab_hits:
            mapped_feat: Optional[str] = None
            method = f"vocab_{hit.match_type}"

            # 3a. Preferred canonical HPO label -> ML-1 catalog key
            std_lower = normalize_input_text(hit.standard_name)
            if std_lower in HPO_LABEL_TO_ML1_FEATURE:
                cand = HPO_LABEL_TO_ML1_FEATURE[std_lower]
                if cand in catalog_set:
                    mapped_feat = cand
            elif hit.concept_id in hpo_to_catalog:
                # 3b. Direct HPO concept_id -> ML-1 catalog feature reverse lookup
                mapped_feat = hpo_to_catalog[hit.concept_id]
            elif std_lower.replace(" ", "_") in catalog_set:
                mapped_feat = std_lower.replace(" ", "_")

            if mapped_feat:
                # Respect mild/halka fever qualifier when HPO resolves to generic Fever
                if mapped_feat == "high_fever" and re.search(r"\b(mild|low\s*grade|halka)\b", norm_phrase):
                    mapped_feat = "mild_fever"
                _record_match(
                    raw_val=raw_sym,
                    feat=mapped_feat,
                    method=method,
                    hpo_cid=hit.concept_id,
                    hpo_name=hit.standard_name,
                    confidence=hit.confidence,
                )
                resolved_any = True

        if not resolved_any:
            unrecognized_inputs.append(raw_sym)

    insufficient = len(matched_features) < MIN_SPECIFIC_SYMPTOM_COUNT
    warning = LOW_SPECIFICITY_WARNING_MESSAGE if insufficient else None

    return SymptomResolutionResult(
        matched_features=matched_features,
        unrecognized_inputs=unrecognized_inputs,
        resolution_traces=traces,
        insufficient_symptom_context=insufficient,
        specificity_warning=warning,
    )
