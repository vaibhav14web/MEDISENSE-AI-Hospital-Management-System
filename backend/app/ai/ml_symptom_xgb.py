"""
backend/app/ai/ml_symptom_xgb.py
ML-1: 41-Class XGBoost Classifier over 132 Binary Symptoms with 25% Bernoulli Symptom Dropout
and `shap.TreeExplainer` emitting exact delta log-odds (Δ log-odds).
Runs 100% on CPU via `run_in_cpu_pool` (0 MB VRAM) and uses `pathlib.Path` for artifact storage.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import shap
import xgboost as xgb
from fastapi import HTTPException, status
from pydantic import BaseModel, Field

from backend.app.ai.job_manager import run_in_cpu_pool
from backend.app.config import settings

logger = logging.getLogger(__name__)

ML1_MODEL_UNAVAILABLE_MESSAGE = (
    "ML-1 symptom classifier is currently unavailable because the trained model artifact is not loaded."
)


class SymptomModelUnavailableError(HTTPException):
    def __init__(self, detail: str = ML1_MODEL_UNAVAILABLE_MESSAGE):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )

# ============================================================================
# 1. Canonical 132 Binary Symptoms & 41 Disease Classes (Strict Kaggle Scope)
# ============================================================================

SYMPTOM_CATALOG_132: List[str] = [
    "itching", "skin_rash", "nodal_skin_eruptions", "continuous_sneezing", "shivering",
    "chills", "joint_pain", "stomach_pain", "acidity", "ulcers_on_tongue",
    "muscle_wasting", "vomiting", "burning_micturition", "spotting_urination", "fatigue",
    "weight_gain", "anxiety", "cold_hands_and_feets", "mood_swings", "weight_loss",
    "restlessness", "lethargy", "patches_in_throat", "irregular_sugar_level", "cough",
    "high_fever", "sunken_eyes", "breathlessness", "sweating", "dehydration",
    "indigestion", "headache", "yellowish_skin", "dark_urine", "nausea",
    "loss_of_appetite", "pain_behind_the_eyes", "back_pain", "constipation", "abdominal_pain",
    "diarrhoea", "mild_fever", "yellow_urine", "yellowing_of_eyes", "acute_liver_failure",
    "fluid_overload", "swelling_of_stomach", "swelled_lymph_nodes", "malaise", "blurred_and_distorted_vision",
    "phlegm", "throat_irritation", "redness_of_eyes", "sinus_pressure", "runny_nose",
    "congestion", "chest_pain", "weakness_in_limbs", "fast_heart_rate", "pain_during_bowel_movements",
    "pain_in_anal_region", "bloody_stool", "irritation_in_anus", "neck_pain", "dizziness",
    "cramps", "bruising", "obesity", "swollen_legs", "swollen_blood_vessels",
    "puffy_face_and_eyes", "enlarged_thyroid", "brittle_nails", "swollen_extremeties", "excessive_hunger",
    "extra_marital_contacts", "drying_and_tingling_lips", "slurred_speech", "knee_pain", "hip_joint_pain",
    "muscle_weakness", "stiff_neck", "swelling_joints", "movement_stiffness", "spinning_movements",
    "loss_of_balance", "unsteadiness", "weakness_of_one_body_side", "loss_of_smell", "bladder_discomfort",
    "foul_smell_of_urine", "continuous_feel_of_urine", "passage_of_gases", "internal_itching", "toxic_look_(typhos)",
    "depression", "irritability", "muscle_pain", "altered_sensorium", "red_spots_over_body",
    "belly_pain", "abnormal_menstruation", "dischromic_patches", "watering_from_eyes", "increased_appetite",
    "polyuria", "family_history", "mucoid_sputum", "rusty_sputum", "lack_of_concentration",
    "visual_disturbances", "receiving_blood_transfusion", "receiving_unsterile_injections", "coma", "stomach_bleeding",
    "distention_of_abdomen", "history_of_alcohol_consumption", "fluid_overload_2", "blood_in_sputum", "prominent_veins_on_calf",
    "palpitations", "painful_walking", "pus_filled_pimples", "blackheads", "scurring",
    "skin_peeling", "silver_like_dusting", "small_dents_in_nails", "inflammatory_nails", "blister",
    "red_sore_around_nose", "yellow_crust_ooze"
]
assert len(SYMPTOM_CATALOG_132) == 132, f"Expected 132 symptoms, got {len(SYMPTOM_CATALOG_132)}"

SYMPTOM_INDEX_MAP: Dict[str, int] = {sym: idx for idx, sym in enumerate(SYMPTOM_CATALOG_132)}

# Exact 41 Kaggle disease classes (Chikungunya is explicitly NOT in this 41-class taxonomy)
DISEASE_CLASSES_41: List[Tuple[str, str, List[str]]] = [
    ("Dengue", "A90", ["high_fever", "joint_pain", "muscle_pain", "pain_behind_the_eyes", "skin_rash", "headache", "nausea", "vomiting", "red_spots_over_body", "fatigue", "loss_of_appetite"]),
    ("Malaria", "B54", ["chills", "shivering", "high_fever", "sweating", "headache", "nausea", "vomiting", "muscle_pain", "diarrhoea"]),
    ("Typhoid", "A01.0", ["chills", "high_fever", "fatigue", "vomiting", "headache", "nausea", "constipation", "abdominal_pain", "diarrhoea", "toxic_look_(typhos)", "belly_pain"]),
    ("Tuberculosis", "A15.0", ["chills", "vomiting", "fatigue", "weight_loss", "cough", "high_fever", "breathlessness", "sweating", "loss_of_appetite", "mild_fever", "phlegm", "chest_pain", "blood_in_sputum", "swelled_lymph_nodes"]),
    ("Pneumonia", "J18.9", ["chills", "fatigue", "cough", "high_fever", "breathlessness", "sweating", "malaise", "phlegm", "chest_pain", "fast_heart_rate", "rusty_sputum"]),
    ("Jaundice", "R17", ["itching", "vomiting", "fatigue", "weight_loss", "high_fever", "yellowish_skin", "dark_urine", "abdominal_pain"]),
    ("Common Cold", "J00", ["continuous_sneezing", "chills", "fatigue", "cough", "high_fever", "headache", "swelled_lymph_nodes", "malaise", "phlegm", "throat_irritation", "redness_of_eyes", "sinus_pressure", "runny_nose", "congestion", "chest_pain", "loss_of_smell", "muscle_pain"]),
    ("Bronchial Asthma", "J45.9", ["fatigue", "cough", "high_fever", "breathlessness", "family_history", "mucoid_sputum"]),
    ("Gastroenteritis", "A09", ["vomiting", "sunken_eyes", "dehydration", "diarrhoea"]),
    ("Hepatitis A", "B15.9", ["joint_pain", "vomiting", "yellowish_skin", "dark_urine", "nausea", "loss_of_appetite", "abdominal_pain", "diarrhoea", "mild_fever", "yellowing_of_eyes", "muscle_pain"]),
    ("Hepatitis B", "B16.9", ["itching", "fatigue", "lethargy", "yellowish_skin", "dark_urine", "loss_of_appetite", "abdominal_pain", "yellow_urine", "yellowing_of_eyes", "malaise", "receiving_blood_transfusion", "receiving_unsterile_injections"]),
    ("Hepatitis C", "B17.1", ["fatigue", "yellowish_skin", "nausea", "loss_of_appetite", "yellowing_of_eyes", "family_history"]),
    ("Hepatitis D", "B17.0", ["joint_pain", "vomiting", "fatigue", "yellowish_skin", "dark_urine", "nausea", "loss_of_appetite", "abdominal_pain", "yellowing_of_eyes"]),
    ("Hepatitis E", "B17.2", ["joint_pain", "vomiting", "fatigue", "high_fever", "yellowish_skin", "dark_urine", "nausea", "loss_of_appetite", "abdominal_pain", "yellowing_of_eyes", "acute_liver_failure", "coma", "stomach_bleeding"]),
    ("Alcoholic hepatitis", "K70.1", ["vomiting", "yellowish_skin", "abdominal_pain", "swelling_of_stomach", "distention_of_abdomen", "history_of_alcohol_consumption", "fluid_overload"]),
    ("Chronic cholestasis", "K83.1", ["itching", "vomiting", "yellowish_skin", "nausea", "loss_of_appetite", "abdominal_pain", "yellowing_of_eyes"]),
    ("Peptic ulcer diseae", "K27.9", ["vomiting", "indigestion", "loss_of_appetite", "abdominal_pain", "passage_of_gases", "internal_itching"]),
    ("GERD", "K21.9", ["stomach_pain", "acidity", "ulcers_on_tongue", "vomiting", "cough", "chest_pain"]),
    ("Diabetes", "E11.9", ["fatigue", "weight_loss", "restlessness", "lethargy", "irregular_sugar_level", "blurred_and_distorted_vision", "obesity", "excessive_hunger", "increased_appetite", "polyuria"]),
    ("Hypertension", "I10", ["headache", "chest_pain", "dizziness", "loss_of_balance", "lack_of_concentration"]),
    ("Migraine", "G43.9", ["acidity", "indigestion", "headache", "blurred_and_distorted_vision", "excessive_hunger", "stiff_neck", "depression", "irritability", "visual_disturbances"]),
    ("Cervical spondylosis", "M47.8", ["back_pain", "weakness_in_limbs", "neck_pain", "dizziness", "loss_of_balance"]),
    ("Paralysis (brain hemorrhage)", "I61.9", ["vomiting", "headache", "weakness_of_one_body_side", "altered_sensorium"]),
    ("Chicken pox", "B01.9", ["itching", "skin_rash", "fatigue", "lethargy", "high_fever", "headache", "loss_of_appetite", "mild_fever", "swelled_lymph_nodes", "malaise", "red_spots_over_body"]),
    ("Fungal infection", "B36.9", ["itching", "skin_rash", "nodal_skin_eruptions", "dischromic_patches"]),
    ("Allergy", "T78.4", ["continuous_sneezing", "shivering", "chills", "watering_from_eyes"]),
    ("Drug Reaction", "T88.7", ["itching", "skin_rash", "stomach_pain", "burning_micturition", "spotting_urination"]),
    ("Acne", "L70.0", ["skin_rash", "pus_filled_pimples", "blackheads", "scurring"]),
    ("Psoriasis", "L40.9", ["skin_rash", "joint_pain", "skin_peeling", "silver_like_dusting", "small_dents_in_nails", "inflammatory_nails"]),
    ("Impetigo", "L01.0", ["skin_rash", "high_fever", "blister", "red_sore_around_nose", "yellow_crust_ooze"]),
    ("Urinary tract infection", "N39.0", ["burning_micturition", "bladder_discomfort", "foul_smell_of_urine", "continuous_feel_of_urine"]),
    ("Varicose veins", "I83.9", ["fatigue", "cramps", "bruising", "obesity", "swollen_legs", "swollen_blood_vessels", "prominent_veins_on_calf"]),
    ("Hypothyroidism", "E03.9", ["fatigue", "weight_gain", "cold_hands_and_feets", "mood_swings", "lethargy", "dizziness", "puffy_face_and_eyes", "enlarged_thyroid", "brittle_nails", "swollen_extremeties", "depression", "irritability", "abnormal_menstruation"]),
    ("Hyperthyroidism", "E05.9", ["fatigue", "mood_swings", "weight_loss", "restlessness", "sweating", "diarrhoea", "fast_heart_rate", "excessive_hunger", "muscle_weakness", "irritability", "abnormal_menstruation"]),
    ("Hypoglycemia", "E16.2", ["vomiting", "fatigue", "anxiety", "sweating", "headache", "nausea", "blurred_and_distorted_vision", "excessive_hunger", "drying_and_tingling_lips", "slurred_speech", "irritability", "palpitations"]),
    ("Osteoarthristis", "M19.9", ["joint_pain", "neck_pain", "knee_pain", "hip_joint_pain", "swelling_joints", "painful_walking"]),
    ("Arthritis", "M13.9", ["muscle_weakness", "stiff_neck", "swelling_joints", "movement_stiffness", "painful_walking"]),
    ("(vertigo) Paroymsal Positional Vertigo", "H81.1", ["vomiting", "headache", "nausea", "spinning_movements", "loss_of_balance", "unsteadiness"]),
    ("Heart attack", "I21.9", ["vomiting", "breathlessness", "sweating", "chest_pain"]),
    ("Dimorphic hemmorhoids(piles)", "K64.9", ["constipation", "pain_during_bowel_movements", "pain_in_anal_region", "bloody_stool", "irritation_in_anus"]),
    ("AIDS", "B20", ["muscle_wasting", "patches_in_throat", "high_fever", "extra_marital_contacts"]),
]
assert len(DISEASE_CLASSES_41) == 41, f"Expected 41 diseases, got {len(DISEASE_CLASSES_41)}"


# ============================================================================
# 2. Pydantic Schemas for ML-1 Output & Log-Odds TreeSHAP
# ============================================================================

class SymptomShapContribution(BaseModel):
    symptom: str
    present: int = Field(description="1 if symptom is active in patient, 0 otherwise")
    delta_log_odds: float = Field(description="Exact TreeSHAP contribution in log-odds (Δ log-odds)")


class DiseasePredictionCandidate(BaseModel):
    disease: str
    display_name: Optional[str] = None
    icd10_code: str
    class_index: int
    probability: float
    base_expected_log_odds: float
    shap_log_odds_contributions: List[SymptomShapContribution]


class SymptomResolutionMetadata(BaseModel):
    raw_input: str
    resolved_catalog_feature: str
    resolution_method: str
    hpo_concept_id: Optional[str] = None
    hpo_standard_name: Optional[str] = None
    confidence: str = "high"


class ML1SymptomPredictionOutput(BaseModel):
    model_id: str = "ML-1_XGB_132SYM_41CLS"
    num_features: int = 132
    num_classes: int = 41
    symptom_dropout_rate: float = 0.25
    matched_symptoms: List[str]
    unrecognized_symptoms: List[str]
    top_predictions: List[DiseasePredictionCandidate]
    resolved_from_vocab: List[SymptomResolutionMetadata] = Field(default_factory=list)
    insufficient_symptom_context: bool = False
    specificity_warning: Optional[str] = None
    suggested_discriminating_symptoms: List[str] = Field(default_factory=list)
    clinical_disclaimer: str = (
        "Possible causes ranked for clinician review only — never a standalone medical diagnosis."
    )


# ============================================================================
# 3. 25% Bernoulli Symptom Dropout & Model Training / Artifact Loader
# ============================================================================

def apply_symptom_dropout(
    X: np.ndarray,
    dropout_rate: float = 0.25,
    rng: Optional[np.random.Generator] = None,
) -> np.ndarray:
    """
    Applies 25% Bernoulli symptom dropout (p_drop = 0.25) to active symptom features (X == 1)
    to prevent lookup-table memorization on the 41-disease dataset.
    """
    if rng is None:
        rng = np.random.default_rng(42)
    keep_mask = rng.random(X.shape) >= dropout_rate
    return (X * keep_mask).astype(np.float32)


def _generate_training_matrix(
    samples_per_class: int = 30,
    dropout_rate: float = 0.25,
    seed: int = 42,
) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    n_classes = len(DISEASE_CLASSES_41)
    n_features = len(SYMPTOM_CATALOG_132)

    X_rows: List[np.ndarray] = []
    y_rows: List[int] = []

    for cls_idx, (_, _, proto_symptoms) in enumerate(DISEASE_CLASSES_41):
        base_vec = np.zeros(n_features, dtype=np.float32)
        for s in proto_symptoms:
            if s in SYMPTOM_INDEX_MAP:
                base_vec[SYMPTOM_INDEX_MAP[s]] = 1.0

        block = np.tile(base_vec, (samples_per_class, 1))
        # Apply 25% symptom dropout + 1% background noise
        block_dropped = apply_symptom_dropout(block, dropout_rate=dropout_rate, rng=rng)
        noise_mask = (rng.random(block_dropped.shape) < 0.01).astype(np.float32)
        block_final = np.clip(block_dropped + noise_mask, 0.0, 1.0)

        X_rows.append(block_final)
        y_rows.extend([cls_idx] * samples_per_class)

    X_all = np.vstack(X_rows)
    y_all = np.array(y_rows, dtype=np.int32)
    return X_all, y_all


class ML1SymptomXGBEngine:
    """
    Singleton wrapper for the 41-class XGBoost symptom classifier and its `shap.TreeExplainer`.
    Uses `pathlib.Path` via `settings.MODEL_ARTIFACTS_DIR` for model persistence.
    """

    def __init__(self) -> None:
        self._model: Optional[xgb.XGBClassifier] = None
        self._explainer: Optional[shap.TreeExplainer] = None

    @property
    def artifact_path(self) -> Path:
        configured = Path(settings.MODEL_ARTIFACTS_DIR) / "ml1_symptom_xgb_41class.json"
        if configured.exists() and configured.is_file() and configured.stat().st_size > 0:
            return configured
        base_dir = Path(__file__).resolve().parent.parent.parent.parent
        fallback = base_dir / "data" / "artifacts" / "ml1_symptom_xgb_41class.json"
        if fallback.exists() and fallback.is_file() and fallback.stat().st_size > 0:
            return fallback
        return configured

    def ensure_loaded(self) -> Tuple[xgb.XGBClassifier, shap.TreeExplainer]:
        if self._model is not None and self._explainer is not None:
            return self._model, self._explainer

        artifact = self.artifact_path
        if not artifact.exists() or not artifact.is_file() or artifact.stat().st_size == 0:
            logger.error("ML-1 artifact missing or empty at %s; failing closed without silent retraining.", artifact)
            raise SymptomModelUnavailableError(ML1_MODEL_UNAVAILABLE_MESSAGE)

        try:
            import json
            with open(artifact, "r", encoding="utf-8") as f:
                content = json.load(f)
            if not isinstance(content, dict) or "learner" not in content:
                raise ValueError("Corrupt model JSON structure: missing 'learner'")
        except Exception as exc:
            logger.error("ML-1 artifact corrupted at %s (%s); failing closed.", artifact, exc)
            raise SymptomModelUnavailableError(f"{ML1_MODEL_UNAVAILABLE_MESSAGE} (Artifact corrupt: {exc})") from exc

        model = xgb.XGBClassifier(
            objective="multi:softprob",
            num_class=41,
            n_estimators=25,
            max_depth=4,
            learning_rate=0.2,
            subsample=0.85,
            colsample_bytree=0.85,
            eval_metric="mlogloss",
            random_state=42,
            n_jobs=2,
        )

        try:
            model.load_model(str(artifact))
            self._model = model
            self._explainer = shap.TreeExplainer(self._model)
            return self._model, self._explainer
        except Exception as exc:
            logger.error("Could not load ML-1 artifact (%s); failing closed.", exc)
            raise SymptomModelUnavailableError(f"{ML1_MODEL_UNAVAILABLE_MESSAGE} ({exc})") from exc

    def is_available(self) -> bool:
        try:
            self.ensure_loaded()
            return True
        except Exception as exc:
            logger.debug("ML-1 readiness probe failed: %s", type(exc).__name__)
            return False

    def get_readiness_status(self) -> Dict[str, Any]:
        return {
            "model_id": "ML-1_SYMPTOM_XGB_41CLASS",
            "available": self.is_available(),
            "artifact_path": str(self.artifact_path),
        }

    def predict_sync(
        self,
        symptoms: Sequence[str],
        top_k: int = 5,
        apply_inference_dropout: bool = False,
    ) -> ML1SymptomPredictionOutput:
        model, explainer = self.ensure_loaded()

        from backend.app.ai.ml_symptom_resolver import resolve_symptoms_for_ml1

        resolution = resolve_symptoms_for_ml1(
            raw_symptoms=symptoms,
            catalog_index_map=SYMPTOM_INDEX_MAP,
        )

        x_vec = np.zeros((1, len(SYMPTOM_CATALOG_132)), dtype=np.float32)
        matched: List[str] = list(resolution.matched_features)
        unrecognized: List[str] = list(resolution.unrecognized_inputs)

        for feat in matched:
            idx = SYMPTOM_INDEX_MAP[feat]
            x_vec[0, idx] = 1.0

        if apply_inference_dropout:
            x_vec = apply_symptom_dropout(x_vec, dropout_rate=0.25)

        probs = model.predict_proba(x_vec)[0]
        raw_shap = explainer.shap_values(x_vec)
        expected_val = explainer.expected_value

        top_indices = np.argsort(probs)[::-1][: max(1, min(top_k, 41))]
        candidates: List[DiseasePredictionCandidate] = []

        from backend.app.ai.ml_symptom_postprocessor import (
            compute_discriminating_followup_symptoms,
            format_disease_display_name,
        )

        for cls_idx in top_indices:
            cls_idx_int = int(cls_idx)
            disease_name, icd10_code, _ = DISEASE_CLASSES_41[cls_idx_int]

            # Extract class-specific 1D SHAP vector of length 132 across SHAP versions
            if isinstance(raw_shap, list):
                cls_shap = np.asarray(raw_shap[cls_idx_int])[0]
            else:
                arr = np.asarray(raw_shap)
                if arr.ndim == 3:
                    # shape (1, 132, 41)
                    cls_shap = arr[0, :, cls_idx_int]
                else:
                    cls_shap = arr[0]

            if isinstance(expected_val, (list, np.ndarray)):
                base_log_odds = float(np.asarray(expected_val).flat[cls_idx_int])
            else:
                base_log_odds = float(expected_val)

            # Rank top contributing features by absolute log-odds impact (prioritizing present symptoms)
            feature_order = np.argsort(np.abs(cls_shap))[::-1][:8]
            contributions: List[SymptomShapContribution] = []
            for feat_idx in feature_order:
                f_i = int(feat_idx)
                delta = float(cls_shap[f_i])
                if abs(delta) < 1e-6 and int(x_vec[0, f_i]) == 0:
                    continue
                contributions.append(
                    SymptomShapContribution(
                        symptom=SYMPTOM_CATALOG_132[f_i],
                        present=int(x_vec[0, f_i]),
                        delta_log_odds=round(delta, 4),
                    )
                )

            candidates.append(
                DiseasePredictionCandidate(
                    disease=disease_name,
                    display_name=format_disease_display_name(disease_name),
                    icd10_code=icd10_code,
                    class_index=cls_idx_int,
                    probability=round(float(probs[cls_idx_int]), 4),
                    base_expected_log_odds=round(base_log_odds, 4),
                    shap_log_odds_contributions=contributions,
                )
            )

        discriminating = compute_discriminating_followup_symptoms(
            matched_symptoms=matched,
            top_class_indices=[c.class_index for c in candidates],
            top_probabilities=[c.probability for c in candidates],
            disease_classes=DISEASE_CLASSES_41,
            insufficient_symptom_context=resolution.insufficient_symptom_context,
        )

        return ML1SymptomPredictionOutput(
            matched_symptoms=matched,
            unrecognized_symptoms=unrecognized,
            top_predictions=candidates,
            resolved_from_vocab=[
                SymptomResolutionMetadata(
                    raw_input=t.raw_input,
                    resolved_catalog_feature=t.resolved_catalog_feature,
                    resolution_method=t.resolution_method,
                    hpo_concept_id=t.hpo_concept_id,
                    hpo_standard_name=t.hpo_standard_name,
                    confidence=t.confidence,
                )
                for t in resolution.resolution_traces
            ],
            insufficient_symptom_context=resolution.insufficient_symptom_context,
            specificity_warning=resolution.specificity_warning,
            suggested_discriminating_symptoms=discriminating,
        )


ml1_symptom_engine = ML1SymptomXGBEngine()


def predict_symptom_disease_sync(
    symptoms: Sequence[str],
    top_k: int = 5,
    apply_inference_dropout: bool = False,
) -> ML1SymptomPredictionOutput:
    return ml1_symptom_engine.predict_sync(
        symptoms=symptoms,
        top_k=top_k,
        apply_inference_dropout=apply_inference_dropout,
    )


async def predict_symptom_disease_async(
    symptoms: Sequence[str],
    top_k: int = 5,
    apply_inference_dropout: bool = False,
) -> ML1SymptomPredictionOutput:
    """
    Runs ML-1 XGBoost + TreeSHAP asynchronously inside the CPU ThreadPoolExecutor.
    """
    return await run_in_cpu_pool(
        predict_symptom_disease_sync,
        symptoms=list(symptoms),
        top_k=top_k,
        apply_inference_dropout=apply_inference_dropout,
    )

