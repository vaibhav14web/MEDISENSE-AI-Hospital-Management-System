/**
 * frontend/src/types/admin.ts
 * Strict TypeScript contracts for Phase 4 Hospital Administration & Public Health Portal.
 * Mirrors backend/app/routers/admin.py and backend/app/ai/ml_india_outbreak_xgb.py.
 */

export interface OpdDiagnosisCount {
  diagnosis_code: string;
  diagnosis_name: string;
  active_cases: number;
}

export interface FefoBatchItem {
  id: string;
  batch_number: string;
  medication_name: string;
  generic_name: string;
  drug_class: string | null;
  strength: string;
  quantity: number;
  unit: string;
  reorder_threshold: number;
  expiry_date: string | null;
  days_to_expiry: number;
  supplier: string | null;
  fefo_status: string;
  is_warning?: boolean;
  is_expiring_soon?: boolean;
}

export interface AuditLogItem {
  id: string;
  actor_user_id?: string;
  actor_role: string;
  actor_name: string;
  actor_email?: string;
  patient_id: string | null;
  action_category: string;
  resource_table: string;
  resource_id: string | null;
  justification: string | null;
  ip_address: string | null;
  created_at: string | null;
}

export interface AdminOverviewResponse {
  states: string[];
  diseases: string[];
  opd_diagnosis_counts: OpdDiagnosisCount[];
  fefo_inventory: FefoBatchItem[];
  security_audit_logs: AuditLogItem[];
}

export interface FefoQueueResponse {
  total: number;
  limit: number;
  offset: number;
  days_warning_threshold: number;
  warning_batches_count: number;
  batches: FefoBatchItem[];
}

export interface AuditLogsResponse {
  total: number;
  limit: number;
  offset: number;
  logs: AuditLogItem[];
}

export type SurgeTier = "CRITICAL" | "HIGH" | "MODERATE" | "LOW";

export interface OutbreakSeriesPoint {
  year: number;
  is_forecast: boolean;
  actual_rate_per_100k: number | null;
  xgb_median_rate: number;
  naive_baseline_rate: number;
  quantile_05_rate: number;
  quantile_95_rate: number;
  cases: number;
  population: number;
}

export interface OutbreakForecastRequest {
  state: string;
  disease: string;
}

export interface OutbreakForecastResponse {
  model_id: string;
  state: string;
  disease: string;
  target_year: number;
  historical_median_rate_per_100k: number;
  latest_actual_rate_per_100k: number;
  next_year_xgb_median_rate: number;
  next_year_quantile_05: number;
  next_year_quantile_95: number;
  next_year_naive_baseline_rate: number;
  next_year_estimated_cases: number;
  surge_tier: SurgeTier;
  composite_surge_tier: SurgeTier;
  yoy_rate_change_pct: number;
  holdout_xgb_mae: number;
  holdout_naive_mae: number;
  holdout_xgb_mape_pct: number;
  holdout_naive_mape_pct: number;
  series: OutbreakSeriesPoint[];
}

export interface AdminReadinessResponse {
  readiness_tier?: string;
  executive_summary?: string;
  surveillance_signals?: string[];
  pharmacy_stock_actions?: string[];
  [key: string]: unknown;
}
