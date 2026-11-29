"""
backend/app/ai/ml_symptom_postprocessor.py
Deterministic Post-Processing Helpers for ML-1 (41-Class Symptom Classifier).

Provides:
1. Clean clinical display names for upstream Kaggle label spelling typos while
   preserving exact raw `disease` class keys for model/test compatibility.
2. Deterministic discriminating follow-up symptom suggestions computed strictly
   from the symmetric difference of `DISEASE_CLASSES_41` prototype symptom lists
   among Top-3 candidates whenever Top-1 confidence is ambiguous (< 0.75),
   Top-1 vs Top-2 margin is narrow (< 0.25), or symptom context is insufficient.
   Zero medical facts are invented.
"""
from __future__ import annotations

from typing import Dict, List, Sequence, Set, Tuple

KAGGLE_DISPLAY_NAME_MAP: Dict[str, str] = {
    "Peptic ulcer diseae": "Peptic Ulcer Disease",
    "Osteoarthristis": "Osteoarthritis",
    "(vertigo) Paroymsal Positional Vertigo": "Benign Paroxysmal Positional Vertigo (BPPV)",
    "Dimorphic hemmorhoids(piles)": "Hemorrhoids (Piles)",
}

AMBIGUITY_PROBABILITY_THRESHOLD: float = 0.75
AMBIGUITY_MARGIN_THRESHOLD: float = 0.25


def format_disease_display_name(raw_disease_name: str) -> str:
    """Returns a typo-corrected display label without mutating the canonical class key."""
    return KAGGLE_DISPLAY_NAME_MAP.get(raw_disease_name, raw_disease_name)


def compute_discriminating_followup_symptoms(
    matched_symptoms: Sequence[str],
    top_class_indices: Sequence[int],
    top_probabilities: Sequence[float],
    disease_classes: Sequence[Tuple[str, str, List[str]]],
    insufficient_symptom_context: bool = False,
    max_suggestions: int = 6,
) -> List[str]:
    """
    Computes up to `max_suggestions` unreported catalog symptoms that best distinguish
    between the Top-3 predicted candidate classes.

    Triggers when:
      - `insufficient_symptom_context` is True (< 2 symptoms matched), OR
      - Top-1 probability < 0.75, OR
      - Margin between Top-1 and Top-2 probabilities < 0.25.

    A symptom is preferred if it belongs to ONLY ONE of the Top-3 candidate classes
    (high discriminating power) and has not already been reported in `matched_symptoms`.
    """
    if not top_class_indices or not top_probabilities:
        return []

    top1_prob = float(top_probabilities[0])
    top2_prob = float(top_probabilities[1]) if len(top_probabilities) > 1 else 0.0
    is_ambiguous = (
        insufficient_symptom_context
        or top1_prob < AMBIGUITY_PROBABILITY_THRESHOLD
        or (top1_prob - top2_prob) < AMBIGUITY_MARGIN_THRESHOLD
    )
    if not is_ambiguous:
        return []

    reported: Set[str] = set(matched_symptoms)
    top3 = list(top_class_indices[:3])

    # Count how many of the Top-3 candidate classes include each unreported symptom
    symptom_class_freq: Dict[str, int] = {}
    ordered_candidates: List[str] = []
    for cls_idx in top3:
        if 0 <= cls_idx < len(disease_classes):
            _, _, proto_syms = disease_classes[cls_idx]
            for sym in proto_syms:
                if sym in reported:
                    continue
                if sym not in symptom_class_freq:
                    ordered_candidates.append(sym)
                symptom_class_freq[sym] = symptom_class_freq.get(sym, 0) + 1

    # Prioritize symptoms unique to a single candidate class (freq == 1)
    unique_discriminators = [s for s in ordered_candidates if symptom_class_freq[s] == 1]
    shared_secondary = [s for s in ordered_candidates if symptom_class_freq[s] > 1]

    return (unique_discriminators + shared_secondary)[:max_suggestions]
