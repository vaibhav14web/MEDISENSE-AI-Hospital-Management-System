"""
backend/app/ai/ml_india_outbreak_xgb.py
ML-3: Annual State Incidence Rate per 100k Quantile Forecaster.

Uses xgboost.XGBRegressor(objective="reg:quantileerror") with quantile_alpha at 0.05, 0.50, and 0.95.
Features:
- lag_1 rate
- lag_2 rate
- 3-year rolling mean
- 3-year rolling std
- log(1 + population)

Executed via job_manager.run_in_cpu_pool (0 MB GPU VRAM).

Evaluation & Fail-Closed Guarantees:
- Strictly out-of-sample expanding-window rolling-origin cross-validation (walk-forward backtest)
  against Naive Persistence Baseline (rate_pred = rate_{t-1}) on the exact same holdout origins.
- ZERO hardcoded fallback metrics, ZERO fabricated drift/spread heuristics, ZERO silent
  wrong-state or wrong-disease SQL substitutions.
- Fails closed with HTTP 404 if (state, disease) is absent from clinical.india_disease_surveillance,
  and HTTP 503 if fewer than MIN_ANNUAL_OBSERVATIONS (4) annual records exist or if any quantile
  model fails to fit.

Composite Surge Tier rule:
- CRITICAL: YoY Rate Increase >= 25% AND Predicted Cases >= 500 AND Predicted Rate >= State Median.
- HIGH: YoY Rate Increase >= 15% AND Predicted Cases >= 200.
- MODERATE: YoY Rate Increase >= 5%.
- LOW: Rate decrease or stable.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Literal, Optional, Tuple

import numpy as np
import pandas as pd
import xgboost as xgb
from fastapi import HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai.job_manager import run_in_cpu_pool

logger = logging.getLogger(__name__)

SurgeTier = Literal["CRITICAL", "HIGH", "MODERATE", "LOW"]

# Minimum annual records required to build >= 3 supervised rows and >= 1 strictly
# out-of-sample expanding-window walk-forward holdout origin (min_train_samples = 2).
MIN_ANNUAL_OBSERVATIONS = 4
MIN_TRAIN_SAMPLES = 2


class OutbreakDataNotFoundError(HTTPException):
    """Fail-closed HTTP 404 when the requested (state, disease) has no surveillance history."""

    def __init__(self, state: str, disease: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"OUTBREAK_DATA_NOT_FOUND: No historical surveillance records found for "
                f"state='{state}', disease='{disease}' in clinical.india_disease_surveillance."
            ),
        )


class OutbreakForecastUnavailableError(HTTPException):
    """Fail-closed HTTP 503 when surveillance history is insufficient or XGBoost fails to fit."""

    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )


class OutbreakSeriesPoint(BaseModel):
    year: int
    is_forecast: bool = False
    actual_rate_per_100k: Optional[float] = None
    xgb_median_rate: float
    naive_baseline_rate: float
    quantile_05_rate: float
    quantile_95_rate: float
    cases: int
    population: int


class ML3OutbreakForecastOutput(BaseModel):
    model_id: str = "ML-3_INDIA_RATE_QUANTILE_XGB"
    state: str
    disease: str
    target_year: int
    historical_median_rate_per_100k: float
    latest_actual_rate_per_100k: float
    next_year_xgb_median_rate: float
    next_year_quantile_05: float
    next_year_quantile_95: float
    next_year_naive_baseline_rate: float
    next_year_estimated_cases: int
    # Direct / alias attributes requested in specs
    rate_per_100k_p50: float = 0.0
    p50: float = 0.0
    p05: float = 0.0
    p95: float = 0.0
    cases: int = 0
    predicted_cases: int = 0
    naive_baseline_rate: float = 0.0
    surge_tier: SurgeTier = "LOW"
    composite_surge_tier: SurgeTier = "LOW"
    yoy_rate_change_pct: float
    holdout_xgb_mae: float
    holdout_naive_mae: float
    holdout_xgb_mape_pct: float
    holdout_naive_mape_pct: float
    backtest_method: str = "expanding_window_rolling_origin"
    holdout_origins_evaluated: int = 0
    beats_naive_baseline: bool = False
    series: List[OutbreakSeriesPoint] = Field(default_factory=list)


def calculate_composite_surge_tier(
    yoy_rate_change_pct: float,
    predicted_cases: int,
    predicted_rate: float,
    state_median_rate: float,
) -> SurgeTier:
    """
    Evaluates composite surge tier:
    - CRITICAL: YoY Rate Increase >= 25% AND Predicted Cases >= 500 AND Predicted Rate >= State Median
    - HIGH: YoY Rate Increase >= 15% AND Predicted Cases >= 200
    - MODERATE: YoY Rate Increase >= 5%
    - LOW: Rate decrease or stable
    """
    if (
        yoy_rate_change_pct >= 25.0
        and predicted_cases >= 500
        and predicted_rate >= state_median_rate
    ):
        return "CRITICAL"
    if yoy_rate_change_pct >= 15.0 and predicted_cases >= 200:
        return "HIGH"
    if yoy_rate_change_pct >= 5.0:
        return "MODERATE"
    return "LOW"


def _make_quantile_regressor(alpha: float) -> xgb.XGBRegressor:
    return xgb.XGBRegressor(
        objective="reg:quantileerror",
        quantile_alpha=alpha,
        n_estimators=30,
        max_depth=3,
        learning_rate=0.15,
        subsample=0.85,
        random_state=42,
        n_jobs=1,
        tree_method="hist",
    )


def _compute_mae_and_mape(actual: np.ndarray, predicted: np.ndarray) -> Tuple[float, float]:
    errors = np.abs(actual - predicted)
    mae = float(np.mean(errors))
    nonzero = actual > 0.0
    if np.any(nonzero):
        mape = float(np.mean(errors[nonzero] / actual[nonzero]) * 100.0)
    else:
        mape = 0.0
    return mae, mape


def evaluate_rolling_origin_holdout(
    X_all: np.ndarray,
    y_all: np.ndarray,
    naive_all: np.ndarray,
    min_train_samples: int = MIN_TRAIN_SAMPLES,
) -> Tuple[float, float, float, float, int]:
    """
    Strictly out-of-sample expanding-window rolling-origin cross-validation.
    For each origin t in [min_train_samples, len(X_all) - 1]:
      - Fits a fresh median quantile XGBRegressor ONLY on X_all[:t], y_all[:t].
      - Predicts strictly out-of-sample on X_all[t : t + 1].
      - Compares against Naive Persistence (lag_1) on the exact same holdout origins.
    Never evaluates a model on its own training rows and never uses hardcoded fallback metrics.
    """
    n = len(X_all)
    if n <= min_train_samples:
        raise OutbreakForecastUnavailableError(
            f"OUTBREAK_INSUFFICIENT_HISTORY: Need at least {min_train_samples + 1} supervised "
            f"observations for out-of-sample rolling-origin backtest; got {n}."
        )

    oos_actuals: List[float] = []
    oos_xgb_preds: List[float] = []
    oos_naive_preds: List[float] = []

    for t in range(min_train_samples, n):
        reg = _make_quantile_regressor(alpha=0.50)
        reg.fit(X_all[:t], y_all[:t])
        pred_t = float(max(0.0, reg.predict(X_all[t : t + 1])[0]))
        oos_actuals.append(float(y_all[t]))
        oos_xgb_preds.append(pred_t)
        oos_naive_preds.append(float(naive_all[t]))

    actual_arr = np.asarray(oos_actuals, dtype=np.float64)
    xgb_arr = np.asarray(oos_xgb_preds, dtype=np.float64)
    naive_arr = np.asarray(oos_naive_preds, dtype=np.float64)

    xgb_mae, xgb_mape = _compute_mae_and_mape(actual_arr, xgb_arr)
    naive_mae, naive_mape = _compute_mae_and_mape(actual_arr, naive_arr)
    return xgb_mae, naive_mae, xgb_mape, naive_mape, len(oos_actuals)


def train_and_predict_quantiles_sync(
    historical_rows: List[Dict[str, Any]],
    state: str,
    disease: str,
    target_year: int,
) -> ML3OutbreakForecastOutput:
    """
    Synchronous CPU worker routine:
    1. Validates sufficient annual history (>= MIN_ANNUAL_OBSERVATIONS); fails closed with HTTP 503 otherwise.
    2. Prepares time-series features (lag_1, lag_2, rolling_3_mean, rolling_3_std, log_pop).
    3. Runs strictly out-of-sample expanding-window rolling-origin CV vs. Naive Persistence Baseline.
    4. Fits 3 XGBRegressor quantile heads (alpha in [0.05, 0.50, 0.95]); fails closed on any fit error.
    5. Recursively forecasts up to target_year enforcing non-crossing monotonicity (0 <= p05 <= p50 <= p95).
    6. Computes composite surge tier.
    """
    if not historical_rows:
        raise OutbreakDataNotFoundError(state=state, disease=disease)

    df = pd.DataFrame(historical_rows)
    df["year"] = df["year"].astype(int)
    df = df.sort_values("year").reset_index(drop=True)

    if len(df) < MIN_ANNUAL_OBSERVATIONS:
        raise OutbreakForecastUnavailableError(
            f"OUTBREAK_INSUFFICIENT_HISTORY: At least {MIN_ANNUAL_OBSERVATIONS} distinct annual "
            f"surveillance observations are required for state='{state}', disease='{disease}'; "
            f"found {len(df)}."
        )

    years = df["year"].tolist()
    rates = df["incidence_rate_per_100k"].astype(float).tolist()
    cases_list = df["cases"].astype(int).tolist()
    pops = df["population"].astype(int).tolist()

    hist_median = float(np.median(rates))
    last_year = years[-1]
    last_rate = float(rates[-1])
    last_pop = pops[-1]

    # Build supervised feature table: [lag_1, lag_2, rolling_3_mean, rolling_3_std, log_pop]
    feature_rows: List[List[float]] = []
    target_vals: List[float] = []
    naive_preds: List[float] = []

    for i in range(1, len(rates)):
        lag_1 = rates[i - 1]
        lag_2 = rates[i - 2] if i >= 2 else lag_1
        window = rates[max(0, i - 3) : i]
        roll_mean = float(np.mean(window))
        roll_std = float(np.std(window)) if len(window) > 1 else 0.0
        log_pop = float(np.log1p(pops[i]))

        feature_rows.append([lag_1, lag_2, roll_mean, roll_std, log_pop])
        target_vals.append(rates[i])
        naive_preds.append(lag_1)

    X_train = np.asarray(feature_rows, dtype=np.float32)
    y_train = np.asarray(target_vals, dtype=np.float32)
    naive_arr = np.asarray(naive_preds, dtype=np.float64)

    # 1. Strictly out-of-sample expanding-window rolling-origin holdout evaluation
    try:
        xgb_mae, naive_mae, xgb_mape, naive_mape, origins_eval = evaluate_rolling_origin_holdout(
            X_all=X_train,
            y_all=y_train,
            naive_all=naive_arr,
            min_train_samples=MIN_TRAIN_SAMPLES,
        )
    except OutbreakForecastUnavailableError:
        raise
    except Exception as exc:
        logger.error("[ML-3] Rolling-origin backtest failed for %s/%s: %s", state, disease, type(exc).__name__)
        raise OutbreakForecastUnavailableError(
            f"OUTBREAK_BACKTEST_FAILED: Unable to compute out-of-sample rolling-origin evaluation ({type(exc).__name__})."
        ) from exc

    # 2. Fit all 3 final quantile XGBoost regressors strictly — fail closed on any error
    models: Dict[float, xgb.XGBRegressor] = {}
    for alpha in (0.05, 0.50, 0.95):
        try:
            reg = _make_quantile_regressor(alpha=alpha)
            reg.fit(X_train, y_train)
            models[alpha] = reg
        except Exception as exc:
            logger.error("[ML-3] XGBoost quantile fit failed for alpha=%.2f: %s", alpha, type(exc).__name__)
            raise OutbreakForecastUnavailableError(
                f"OUTBREAK_MODEL_FIT_FAILED: Failed to fit quantile regressor alpha={alpha:.2f}."
            ) from exc

    # 3. Assemble historical series points using genuine fitted quantiles (no synthetic spread)
    hist_p05 = models[0.05].predict(X_train)
    hist_p50 = models[0.50].predict(X_train)
    hist_p95 = models[0.95].predict(X_train)

    series_points: List[OutbreakSeriesPoint] = []
    for i in range(len(years)):
        yr = years[i]
        rt = round(float(rates[i]), 2)
        cas = cases_list[i]
        pop = pops[i]
        if i == 0:
            naive_val = rt
            q05_val = rt
            q50_val = rt
            q95_val = rt
        else:
            naive_val = round(float(rates[i - 1]), 2)
            raw_p05 = max(0.0, float(hist_p05[i - 1]))
            raw_p50 = max(0.0, float(hist_p50[i - 1]))
            raw_p95 = max(0.0, float(hist_p95[i - 1]))
            q05_val = round(min(raw_p05, raw_p50, raw_p95), 2)
            q50_val = round(max(q05_val, min(raw_p50, raw_p95)), 2)
            q95_val = round(max(q50_val, raw_p95), 2)

        series_points.append(
            OutbreakSeriesPoint(
                year=yr,
                is_forecast=False,
                actual_rate_per_100k=rt,
                xgb_median_rate=q50_val,
                naive_baseline_rate=naive_val,
                quantile_05_rate=q05_val,
                quantile_95_rate=q95_val,
                cases=cas,
                population=pop,
            )
        )

    # 4. Recursive multistep forecasting up to target_year using ONLY fitted XGBoost quantile heads
    horizon = max(1, target_year - last_year)
    current_rates = list(rates)
    current_pop = last_pop
    curr_year = last_year

    first_forecast_p50: float = 0.0
    first_forecast_p05: float = 0.0
    first_forecast_p95: float = 0.0
    first_forecast_cases: int = 0

    for step in range(1, horizon + 1):
        f_year = curr_year + step
        l1 = current_rates[-1]
        l2 = current_rates[-2] if len(current_rates) >= 2 else l1
        win = current_rates[-3:] if len(current_rates) >= 3 else current_rates
        r_mean = float(np.mean(win))
        r_std = float(np.std(win)) if len(win) > 1 else 0.0
        l_pop = float(np.log1p(current_pop))

        feat = np.array([[l1, l2, r_mean, r_std, l_pop]], dtype=np.float32)

        raw_p05 = max(0.0, float(models[0.05].predict(feat)[0]))
        raw_p50 = max(0.0, float(models[0.50].predict(feat)[0]))
        raw_p95 = max(0.0, float(models[0.95].predict(feat)[0]))

        # Enforce non-crossing monotonicity: 0.0 <= p05 <= p50 <= p95
        pred_p05 = round(min(raw_p05, raw_p50, raw_p95), 2)
        pred_p50 = round(max(pred_p05, min(raw_p50, raw_p95)), 2)
        pred_p95 = round(max(pred_p50, raw_p95), 2)

        est_cases = int(round((pred_p50 * current_pop) / 100_000.0))
        naive_base = round(l1, 2)

        if step == 1:
            first_forecast_p50 = pred_p50
            first_forecast_p05 = pred_p05
            first_forecast_p95 = pred_p95
            first_forecast_cases = est_cases

        series_points.append(
            OutbreakSeriesPoint(
                year=f_year,
                is_forecast=True,
                actual_rate_per_100k=None,
                xgb_median_rate=pred_p50,
                naive_baseline_rate=naive_base,
                quantile_05_rate=pred_p05,
                quantile_95_rate=pred_p95,
                cases=est_cases,
                population=current_pop,
            )
        )
        current_rates.append(pred_p50)

    # YoY Percentage Rate Change for the next forecast year
    yoy_pct = round(((first_forecast_p50 - last_rate) / max(last_rate, 0.1)) * 100.0, 1)

    # Composite Surge Tier
    surge_tier = calculate_composite_surge_tier(
        yoy_rate_change_pct=yoy_pct,
        predicted_cases=first_forecast_cases,
        predicted_rate=first_forecast_p50,
        state_median_rate=hist_median,
    )

    return ML3OutbreakForecastOutput(
        model_id="ML-3_INDIA_RATE_QUANTILE_XGB",
        state=state,
        disease=disease,
        target_year=target_year,
        historical_median_rate_per_100k=round(hist_median, 2),
        latest_actual_rate_per_100k=round(last_rate, 2),
        next_year_xgb_median_rate=first_forecast_p50,
        next_year_quantile_05=first_forecast_p05,
        next_year_quantile_95=first_forecast_p95,
        next_year_naive_baseline_rate=round(last_rate, 2),
        next_year_estimated_cases=first_forecast_cases,
        rate_per_100k_p50=first_forecast_p50,
        p50=first_forecast_p50,
        p05=first_forecast_p05,
        p95=first_forecast_p95,
        cases=first_forecast_cases,
        predicted_cases=first_forecast_cases,
        naive_baseline_rate=round(last_rate, 2),
        surge_tier=surge_tier,
        composite_surge_tier=surge_tier,
        yoy_rate_change_pct=yoy_pct,
        holdout_xgb_mae=round(xgb_mae, 2),
        holdout_naive_mae=round(naive_mae, 2),
        holdout_xgb_mape_pct=round(xgb_mape, 2),
        holdout_naive_mape_pct=round(naive_mape, 2),
        backtest_method="expanding_window_rolling_origin",
        holdout_origins_evaluated=origins_eval,
        beats_naive_baseline=bool(xgb_mae < naive_mae),
        series=series_points,
    )


async def forecast_india_outbreak_async(
    state: str,
    disease: str,
    target_year: int,
    db: AsyncSession,
) -> ML3OutbreakForecastOutput:
    """
    Queries exact historical annual data for (state, disease) from
    `clinical.india_disease_surveillance` and executes ML-3 in the CPU thread pool.
    Strictly fail-closed: never substitutes another state or disease's data.
    """
    clean_state = state.strip()
    clean_disease = disease.strip()

    res = await db.execute(
        text(
            """
            SELECT year,
                   SUM(cases) AS cases,
                   MAX(population) AS population,
                   AVG(incidence_rate_per_100k) AS incidence_rate_per_100k
            FROM clinical.india_disease_surveillance
            WHERE state ILIKE :state AND disease ILIKE :disease
            GROUP BY year
            ORDER BY year ASC
            """
        ),
        {"state": clean_state, "disease": clean_disease},
    )
    rows = [dict(r) for r in res.mappings().all()]

    if not rows:
        raise OutbreakDataNotFoundError(state=clean_state, disease=clean_disease)

    if len(rows) < MIN_ANNUAL_OBSERVATIONS:
        raise OutbreakForecastUnavailableError(
            f"OUTBREAK_INSUFFICIENT_HISTORY: Found only {len(rows)} annual records for "
            f"state='{clean_state}', disease='{clean_disease}' (minimum {MIN_ANNUAL_OBSERVATIONS} required)."
        )

    return await run_in_cpu_pool(
        train_and_predict_quantiles_sync,
        historical_rows=rows,
        state=clean_state,
        disease=clean_disease,
        target_year=target_year,
    )
