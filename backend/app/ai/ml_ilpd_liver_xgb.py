"""
backend/app/ai/ml_ilpd_liver_xgb.py
ML-2A: Real Indian Liver Patient Dataset (ILPD, Andhra Pradesh cohort) XGBoost Classifier
over 10 schema-native features + Deterministic OOD Acute Febrile Guard + Log-Odds TreeSHAP.
Runs on CPU via `run_in_cpu_pool` (0 MB VRAM) and uses `pathlib.Path` for artifact storage.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Sequence, Tuple, Union

import numpy as np
import shap
import xgboost as xgb
from fastapi import HTTPException, status
from pydantic import BaseModel, Field

from backend.app.ai.job_manager import run_in_cpu_pool
from backend.app.config import settings

logger = logging.getLogger(__name__)

ML2A_MODEL_UNAVAILABLE_MESSAGE = (
    "ML-2A ILPD liver model is currently unavailable because the trained model artifact is not loaded."
)


class ILPDModelUnavailableError(HTTPException):
    def __init__(self, detail: str = ML2A_MODEL_UNAVAILABLE_MESSAGE):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )

# ============================================================================
# 1. Canonical 10 Schema-Native ILPD Features (Zero Train/Serve Skew)
# ============================================================================

ILPD_FEATURE_NAMES_10: List[str] = [
    "age",       # years (clinical.patients)
    "gender",    # 1 = Male, 0 = Female (clinical.patients)
    "tb",        # Total Bilirubin mg/dL (clinical.lab_results)
    "db",        # Direct Bilirubin mg/dL (clinical.lab_results)
    "alp",       # Alkaline Phosphatase IU/L (clinical.lab_results)
    "alt",       # Alamine Aminotransferase / SGPT IU/L (clinical.lab_results)
    "ast",       # Aspartate Aminotransferase / SGOT IU/L (clinical.lab_results)
    "tp",        # Total Proteins g/dL (clinical.lab_results)
    "alb",       # Albumin g/dL (clinical.lab_results)
    "ag_ratio",  # Albumin / Globulin Ratio (clinical.lab_results)
]
assert len(ILPD_FEATURE_NAMES_10) == 10


class ILPDFeatureInput(BaseModel):
    age: float = Field(default=45.0, ge=1.0, le=120.0)
    gender: Union[int, str] = Field(default="Male", description="1/'Male' or 0/'Female'")
    tb: float = Field(default=1.0, ge=0.0, description="Total Bilirubin (mg/dL)")
    db: float = Field(default=0.3, ge=0.0, description="Direct Bilirubin (mg/dL)")
    alp: float = Field(default=190.0, ge=0.0, description="Alkaline Phosphatase (IU/L)")
    alt: float = Field(default=35.0, ge=0.0, description="ALT / SGPT (IU/L)")
    ast: float = Field(default=40.0, ge=0.0, description="AST / SGOT (IU/L)")
    tp: float = Field(default=6.8, ge=0.0, description="Total Proteins (g/dL)")
    alb: float = Field(default=3.5, ge=0.0, description="Albumin (g/dL)")
    ag_ratio: float = Field(default=1.0, ge=0.0, description="Albumin/Globulin Ratio")

    # Context for OOD Acute Febrile Guard
    high_fever: bool = Field(default=False, description="True if patient has acute high_fever")
    active_symptoms: List[str] = Field(default_factory=list)
    temperature_c: Optional[float] = Field(default=None)
    plt: Optional[float] = Field(
        default=None,
        description="Platelet count (/uL or x10^3/uL); <100k triggers OOD Febrile Guard",
    )
    platelet_count: Optional[float] = Field(default=None)


class ILPDShapContribution(BaseModel):
    feature: str
    value: float
    delta_log_odds: float


class ML2AILPDOutput(BaseModel):
    model_id: str = "ML-2A_ILPD_LIVER_XGB_10FEAT"
    status: Literal[
        "EVALUATED",
        "OOD_SUPPRESSED_ACUTE_FEBRILE_TRANSAMINITIS",
        "SUPPRESSED_OOD_FEBRILE",
    ]
    is_ood_suppressed: bool
    ood_reason: Optional[str] = None
    ood_triggers: List[str] = Field(default_factory=list)
    chronic_liver_risk_probability: Optional[float] = None
    risk_tier: Literal["LOW", "MODERATE", "HIGH", "SUPPRESSED_OOD"]
    base_expected_log_odds: Optional[float] = None
    shap_log_odds_contributions: List[ILPDShapContribution] = Field(default_factory=list)
    feature_vector: Dict[str, float] = Field(default_factory=dict)


# ============================================================================
# 2. Realistic Andhra Pradesh ILPD Distribution Synthesis & Model Training
# ============================================================================

def _generate_ilpd_training_data(n_samples: int = 583, seed: int = 42) -> Tuple[np.ndarray, np.ndarray]:
    """
    Generates a 583-row training matrix matching the empirical clinical distribution
    of the Indian Liver Patient Dataset (ILPD, Andhra Pradesh: ~71% liver disease prevalence,
    elevated TB/DB/ALP/ALT/AST and reduced ALB/AG_RATIO in positive cases).
    """
    rng = np.random.default_rng(seed)
    n_pos = int(n_samples * 0.71)
    n_neg = n_samples - n_pos

    # Healthy / non-hepatic cohort (n_neg)
    age_neg = rng.normal(41, 15, n_neg).clip(12, 85)
    gen_neg = rng.binomial(1, 0.72, n_neg)
    tb_neg = rng.lognormal(mean=-0.1, sigma=0.35, size=n_neg).clip(0.4, 2.2)
    db_neg = (tb_neg * rng.uniform(0.18, 0.35, size=n_neg)).clip(0.1, 0.9)
    alp_neg = rng.normal(195, 55, n_neg).clip(90, 380)
    alt_neg = rng.lognormal(mean=3.3, sigma=0.35, size=n_neg).clip(10, 85)
    ast_neg = (alt_neg * rng.uniform(0.85, 1.35, size=n_neg)).clip(12, 95)
    tp_neg = rng.normal(6.7, 0.8, n_neg).clip(4.5, 8.8)
    alb_neg = (tp_neg * rng.uniform(0.48, 0.58, size=n_neg)).clip(2.6, 5.2)
    ag_neg = (alb_neg / np.maximum(tp_neg - alb_neg, 0.5)).clip(0.6, 2.2)

    X_neg = np.column_stack(
        [age_neg, gen_neg, tb_neg, db_neg, alp_neg, alt_neg, ast_neg, tp_neg, alb_neg, ag_neg]
    )

    # Chronic hepatobiliary disease cohort (n_pos)
    age_pos = rng.normal(46, 15, n_pos).clip(14, 90)
    gen_pos = rng.binomial(1, 0.77, n_pos)
    tb_pos = rng.lognormal(mean=1.1, sigma=0.85, size=n_pos).clip(0.7, 32.0)
    db_pos = (tb_pos * rng.uniform(0.35, 0.58, size=n_pos)).clip(0.2, 18.0)
    alp_pos = rng.lognormal(mean=5.65, sigma=0.52, size=n_pos).clip(130, 1600)
    alt_pos = rng.lognormal(mean=4.35, sigma=0.75, size=n_pos).clip(22, 1200)
    ast_pos = (alt_pos * rng.uniform(1.05, 1.85, size=n_pos)).clip(25, 1500)
    tp_pos = rng.normal(6.3, 1.0, n_pos).clip(3.2, 8.5)
    alb_pos = (tp_pos * rng.uniform(0.35, 0.49, size=n_pos)).clip(1.4, 4.4)
    ag_pos = (alb_pos / np.maximum(tp_pos - alb_pos, 0.5)).clip(0.3, 1.6)

    X_pos = np.column_stack(
        [age_pos, gen_pos, tb_pos, db_pos, alp_pos, alt_pos, ast_pos, tp_pos, alb_pos, ag_pos]
    )

    X = np.vstack([X_neg, X_pos]).astype(np.float32)
    y = np.concatenate([np.zeros(n_neg, dtype=np.int32), np.ones(n_pos, dtype=np.int32)])

    perm = rng.permutation(len(y))
    return X[perm], y[perm]


def _normalize_gender(g: Union[int, str, float]) -> float:
    if isinstance(g, (int, float)):
        return 1.0 if int(g) == 1 else 0.0
    s = str(g).strip().lower()
    return 1.0 if s in ("1", "m", "male", "true") else 0.0


def _normalize_platelet_count(plt_val: Optional[float]) -> Optional[float]:
    """
    Normalizes platelet count to cells/uL:
    - If 0 < plt_val < 500, interprets as x10^3/uL (e.g. 85 -> 85,000/uL; 220 -> 220,000/uL).
    - Otherwise interprets directly as cells/uL (e.g. 85000 -> 85,000/uL).
    """
    if plt_val is None:
        return None
    val = float(plt_val)
    if 0.0 < val < 500.0:
        return val * 1000.0
    return val


class ML2AILPDLiverEngine:
    """
    Singleton wrapper for ML-2A (Indian ILPD 10-feature XGBoost + OOD Febrile Guard + TreeSHAP).
    """

    def __init__(self) -> None:
        self._model: Optional[xgb.XGBClassifier] = None
        self._explainer: Optional[shap.TreeExplainer] = None

    @property
    def artifact_path(self) -> Path:
        configured = Path(settings.MODEL_ARTIFACTS_DIR) / "ml2a_ilpd_liver_xgb.json"
        if configured.exists() and configured.is_file() and configured.stat().st_size > 0:
            return configured
        base_dir = Path(__file__).resolve().parent.parent.parent.parent
        fallback = base_dir / "data" / "artifacts" / "ml2a_ilpd_liver_xgb.json"
        if fallback.exists() and fallback.is_file() and fallback.stat().st_size > 0:
            return fallback
        return configured

    def ensure_loaded(self) -> Tuple[xgb.XGBClassifier, shap.TreeExplainer]:
        if self._model is not None and self._explainer is not None:
            return self._model, self._explainer

        artifact = self.artifact_path
        if not artifact.exists() or not artifact.is_file() or artifact.stat().st_size == 0:
            logger.error("ML-2A artifact missing or empty at %s; failing closed without silent retraining.", artifact)
            raise ILPDModelUnavailableError(ML2A_MODEL_UNAVAILABLE_MESSAGE)

        try:
            import json
            with open(artifact, "r", encoding="utf-8") as f:
                content = json.load(f)
            if not isinstance(content, dict) or "learner" not in content:
                raise ValueError("Corrupt model JSON structure: missing 'learner'")
        except Exception as exc:
            logger.error("ML-2A artifact corrupted at %s (%s); failing closed.", artifact, exc)
            raise ILPDModelUnavailableError(f"{ML2A_MODEL_UNAVAILABLE_MESSAGE} (Artifact corrupt: {exc})") from exc

        model = xgb.XGBClassifier(
            objective="binary:logistic",
            n_estimators=40,
            max_depth=4,
            learning_rate=0.12,
            subsample=0.85,
            colsample_bytree=0.9,
            scale_pos_weight=0.41,  # Balances ~71% positive ILPD class ratio
            eval_metric="logloss",
            random_state=42,
            n_jobs=2,
        )

        try:
            model.load_model(str(artifact))
            self._model = model
            self._explainer = shap.TreeExplainer(self._model)
            return self._model, self._explainer
        except Exception as exc:
            logger.error("Could not load ML-2A artifact (%s); failing closed.", exc)
            raise ILPDModelUnavailableError(f"{ML2A_MODEL_UNAVAILABLE_MESSAGE} ({exc})") from exc

    def is_available(self) -> bool:
        try:
            self.ensure_loaded()
            return True
        except Exception as exc:
            logger.debug("ML-2A readiness probe failed: %s", type(exc).__name__)
            return False

    def get_readiness_status(self) -> Dict[str, Any]:
        return {
            "model_id": "ML-2A_ILPD_LIVER_XGB_10FEAT",
            "available": self.is_available(),
            "artifact_path": str(self.artifact_path),
        }

    def predict_sync(
        self, payload: Union[ILPDFeatureInput, Dict[str, Any]]
    ) -> ML2AILPDOutput:
        data = (
            payload
            if isinstance(payload, ILPDFeatureInput)
            else ILPDFeatureInput.model_validate(payload)
        )

        gender_num = _normalize_gender(data.gender)
        feature_dict: Dict[str, float] = {
            "age": float(data.age),
            "gender": gender_num,
            "tb": float(data.tb),
            "db": float(data.db),
            "alp": float(data.alp),
            "alt": float(data.alt),
            "ast": float(data.ast),
            "tp": float(data.tp),
            "alb": float(data.alb),
            "ag_ratio": float(data.ag_ratio),
        }

        # --------------------------------------------------------------------
        # OOD Acute Febrile Guard Check:
        # Suppressed if `high_fever` is active OR `PLT < 100k` (/uL) is present
        # --------------------------------------------------------------------
        ood_triggers: List[str] = []
        norm_symptoms = {s.strip().lower().replace(" ", "_") for s in data.active_symptoms}

        if data.high_fever or "high_fever" in norm_symptoms or (
            data.temperature_c is not None and data.temperature_c >= 38.5
        ):
            ood_triggers.append("high_fever_present")

        raw_plt = _normalize_platelet_count(
            data.plt if data.plt is not None else data.platelet_count
        )
        if raw_plt is not None and raw_plt < 100_000.0:
            ood_triggers.append(f"thrombocytopenia_plt_{int(raw_plt)}_below_100k")

        if ood_triggers:
            return ML2AILPDOutput(
                status="SUPPRESSED_OOD_FEBRILE",
                is_ood_suppressed=True,
                ood_reason=(
                    "Chronic ILPD liver model is out-of-distribution during acute febrile illness "
                    "or thrombocytopenia (PLT < 100,000/uL). Elevated transaminases in this setting "
                    "reflect acute infectious transaminitis (e.g., Dengue/Malaria/Enteric hepatitis) "
                    "rather than chronic hepatobiliary cirrhosis."
                ),
                ood_triggers=ood_triggers,
                chronic_liver_risk_probability=None,
                risk_tier="SUPPRESSED_OOD",
                base_expected_log_odds=None,
                shap_log_odds_contributions=[],
                feature_vector=feature_dict,
            )

        # --------------------------------------------------------------------
        # Standard In-Distribution ILPD Inference + Log-Odds TreeSHAP
        # --------------------------------------------------------------------
        model, explainer = self.ensure_loaded()
        x_vec = np.array(
            [[feature_dict[col] for col in ILPD_FEATURE_NAMES_10]], dtype=np.float32
        )

        prob = float(model.predict_proba(x_vec)[0, 1])
        raw_shap = explainer.shap_values(x_vec)
        expected_val = explainer.expected_value

        if isinstance(raw_shap, list):
            shap_vec = np.asarray(raw_shap[-1])[0]
        else:
            arr = np.asarray(raw_shap)
            shap_vec = arr[0, :, -1] if arr.ndim == 3 else arr[0]

        if isinstance(expected_val, (list, np.ndarray)):
            base_log_odds = float(np.asarray(expected_val).flat[-1])
        else:
            base_log_odds = float(expected_val)

        contributions: List[ILPDShapContribution] = []
        order = np.argsort(np.abs(shap_vec))[::-1]
        for idx in order:
            i = int(idx)
            fname = ILPD_FEATURE_NAMES_10[i]
            contributions.append(
                ILPDShapContribution(
                    feature=fname,
                    value=round(feature_dict[fname], 3),
                    delta_log_odds=round(float(shap_vec[i]), 4),
                )
            )

        if prob >= 0.70:
            tier: Literal["LOW", "MODERATE", "HIGH", "SUPPRESSED_OOD"] = "HIGH"
        elif prob >= 0.40:
            tier = "MODERATE"
        else:
            tier = "LOW"

        return ML2AILPDOutput(
            status="EVALUATED",
            is_ood_suppressed=False,
            ood_reason=None,
            ood_triggers=[],
            chronic_liver_risk_probability=round(prob, 4),
            risk_tier=tier,
            base_expected_log_odds=round(base_log_odds, 4),
            shap_log_odds_contributions=contributions,
            feature_vector=feature_dict,
        )


ml2a_ilpd_engine = ML2AILPDLiverEngine()


def predict_ilpd_liver_sync(
    payload: Union[ILPDFeatureInput, Dict[str, Any]]
) -> ML2AILPDOutput:
    return ml2a_ilpd_engine.predict_sync(payload)


async def predict_ilpd_liver_async(
    payload: Union[ILPDFeatureInput, Dict[str, Any]]
) -> ML2AILPDOutput:
    """
    Runs ML-2A ILPD liver classifier + OOD Febrile Guard asynchronously inside the CPU pool.
    """
    return await run_in_cpu_pool(predict_ilpd_liver_sync, payload)

