/**
 * frontend/src/types/nurse.ts
 * Strict TypeScript contracts for Phase 4 Nurse Station & NEWS2 Triage Portal.
 * Mirrors backend/app/routers/nurse.py and backend/app/schemas/orders.py.
 */

export type News2RiskBand = "LOW" | "LOW_MEDIUM" | "MEDIUM" | "HIGH";

export interface NurseVitalsNews2 {
  total_score: number;
  risk_band: News2RiskBand;
  has_single_red_param?: boolean;
  auto_escalate?: boolean;
  clinical_action?: string;
}

export interface NurseLatestVitals {
  respiratory_rate: number;
  oxygen_saturation: number;
  spo2_scale: number;
  is_on_supplemental_o2: boolean;
  systolic_bp: number;
  diastolic_bp: number | null;
  heart_rate: number;
  consciousness_level: string;
  temperature: number;
  height_cm?: number | null;
  weight_kg?: number | null;
  bmi?: number | null;
  recorded_at: string | null;
  news2: NurseVitalsNews2;
}

export interface NurseQueuePatient {
  patient_id: string;
  first_name: string;
  last_name: string;
  full_name: string;
  email: string;
  gender: string | null;
  blood_group: string | null;
  phone: string | null;
  date_of_birth: string | null;
  assignment_type?: string;
  assignment_notes?: string | null;
  latest_vitals: NurseLatestVitals | null;
  active_allergies?: Array<{
    allergen: string;
    severity: string;
    reaction?: string | null;
  }>;
}

export interface NurseEscalationItem {
  id: string;
  patient_id: string;
  patient_name: string;
  triggered_by_rule: string;
  urgency_level: string;
  status: string;
  created_at: string | null;
}

export interface NurseQueueSummary {
  total_assigned: number;
  critical_acuity_count: number;
  moderate_acuity_count: number;
  routine_acuity_count: number;
  unmonitored_count: number;
  unacknowledged_escalations_count: number;
}

export interface NurseShiftInfo {
  shift_start: string | null;
  shift_end: string | null;
  assignment_type: string;
  notes: string | null;
}

export interface NurseQueueResponse {
  patients: NurseQueuePatient[];
  unacknowledged_escalations: NurseEscalationItem[];
  summary: NurseQueueSummary;
  shift: NurseShiftInfo | null;
}

export interface EscalationAcknowledgeResponse {
  escalation_id: string;
  status: string;
  acknowledged_by: string;
  acknowledged_at: string;
  message: string;
}

export interface NurseVitalsCreateRequest {
  respiratory_rate: number;
  oxygen_saturation: number;
  spo2_scale: 1 | 2;
  is_on_supplemental_o2: boolean;
  systolic_bp: number;
  diastolic_bp?: number | null;
  heart_rate: number;
  consciousness_level: "A" | "C" | "V" | "P" | "U";
  temperature: number;
  height_cm?: number | null;
  weight_kg?: number | null;
}

export interface NurseVitalsCreateResponse {
  vitals_id: string;
  patient_id: string;
  bmi: number | null;
  total_score: number;
  risk_band: News2RiskBand;
  has_single_red_param: boolean;
  auto_escalate: boolean;
  clinical_action: string;
  escalation_id: string | null;
}

export interface NurseLabEntry {
  test_code: string;
  test_name?: string;
  numeric_value: number;
  unit?: string;
  reference_range?: string;
  abnormal_flag?: boolean | null;
}

export interface NurseLabsCreateRequest {
  labs: NurseLabEntry[];
}

export interface NurseOrderItem {
  id: string;
  patient_id: string;
  doctor_id: string;
  order_type: "LAB_TEST" | "IMAGING" | "NURSING_CARE" | string;
  order_code: string;
  order_title: string;
  clinical_instructions: string | null;
  urgency: "STAT" | "URGENT" | "ROUTINE" | string;
  status: "PENDING" | "IN_PROGRESS" | "COMPLETED" | "DISCONTINUED" | string;
  assigned_nurse_id: string | null;
  completed_by: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
  doctor_name?: string | null;
  patient_name?: string | null;
}

export interface NurseOrdersQueueResponse {
  orders: NurseOrderItem[];
  total: number;
  stat_count: number;
  urgent_count: number;
  routine_count: number;
}

export interface NurseSbarResponse {
  situation?: string;
  background?: string;
  assessment?: string;
  recommendation?: string;
  urgency_level?: string;
  provenance?: {
    patient_id: string;
    vitals_id: string;
    vitals_recorded_at: string;
    news2_score: number;
    news2_risk_band: string;
    verified_guideline_id: string;
  };
  [key: string]: unknown;
}
