// ============================================================================
// MediSense (AI-HMS) — Phase 3 Doctor Dashboard & AI Studio TypeScript Types
// File: frontend/src/types/doctor.ts
//
// Strictly aligns with PostgreSQL 18 schemas & FastAPI models:
// - Doctor Queue (GET /api/v1/doctor/patients)
// - Patient Workbench (GET /api/v1/doctor/patients/{id}/workbench)
// - ML-1 Symptom Classifier + TreeSHAP (POST /api/v1/ai/ml/symptom-predict)
// - Physician Prediction Sign-Off (POST /api/v1/doctor/predictions/{id}/review)
// - Voice Dictation & LLM Parsing (POST /api/v1/ai/llm/parse-prescription)
// - 6-Stage Fail-Closed Rx Safety Gate (POST /api/v1/doctor/prescriptions/preview-safety, commit)
// - Positive Indication Concordance Advisory (POST /api/v1/doctor/prescriptions/indication-advisory)
// - Chest X-Ray DenseNet-121 & Grad-CAM (POST /api/v1/ai/dl/chest-xray)
// - Structured Doctor SOAP Note (POST /api/v1/doctor/patients/{id}/soap-compiler)
// - CPOE Physician Orders (GET/POST /api/v1/doctor/patients/{id}/orders)
// ============================================================================

import type { News2Details, News2ParameterScores } from "./patient";

// ----------------------------------------------------------------------------
// 1. Doctor Patient Queue & Roster
// ----------------------------------------------------------------------------

export interface DoctorQueuePatient {
  patient_id: string; // UUID
  full_name: string;
  age: number;
  gender: string;
  blood_group: string;
  in_care_scope: boolean;
  news2_score?: number;
  risk_band?: "LOW" | "LOW_MEDIUM" | "MEDIUM" | "HIGH" | "EMERGENCY";
  status?: string; // "scheduled" | "admitted" | "opd" | "in_progress" | "arrived"
  pending_orders_count?: number;
  active_encounter_id?: string | null;
  appointment_time?: string | null;
}

export interface DoctorQueueResponse {
  patients: DoctorQueuePatient[];
}

// ----------------------------------------------------------------------------
// 2. Patient Workbench Data Payload (GET /doctor/patients/{id}/workbench)
// ----------------------------------------------------------------------------

export interface DoctorPatientProfile {
  patient_id: string;
  full_name: string;
  first_name: string;
  last_name: string | null;
  age: number;
  date_of_birth: string | null;
  gender: string;
  blood_group: string;
  phone: string | null;
  address: string | null;
  email: string;
}

export interface DoctorVitalsRecord {
  id?: string;
  respiratory_rate: number;
  oxygen_saturation: number;
  spo2_scale: number;
  is_on_supplemental_o2: boolean;
  systolic_bp: number;
  diastolic_bp: number | null;
  heart_rate: number;
  consciousness_level: "A" | "C" | "V" | "P" | "U" | string;
  temperature: number;
  height_cm: number | null;
  weight_kg: number | null;
  recorded_at: string | null;
  news2: News2Details;
}

export interface DoctorAllergyItem {
  id: string;
  allergen: string;
  allergen_type: "DRUG" | "FOOD" | "ENVIRONMENTAL" | string;
  drug_class: string | null;
  severity: "mild" | "moderate" | "severe" | "life_threatening";
  reaction: string | null;
}

export interface DoctorLabResultItem {
  id: string;
  test_name: string;
  test_code: string;
  result_value: string;
  numeric_value: number | null;
  unit: string;
  reference_range: string;
  abnormal_flag: boolean;
  performed_at: string | null;
}

export interface DoctorSymptomItem {
  id?: string;
  symptom_name: string;
  symptom_code?: string;
  severity?: "mild" | "moderate" | "severe" | string;
}

export interface DoctorDiagnosisItem {
  id: string;
  diagnosis_code: string; // ICD-10
  diagnosis_name: string;
  status: "active" | "resolved" | "chronic" | string;
  diagnosed_at: string | null;
}

export interface DoctorPrescriptionItem {
  id: string;
  medication_name: string;
  generic_name: string;
  drug_class: string;
  dosage: string;
  frequency: string;
  route: string;
  duration: string;
  status: "active" | "completed" | "discontinued" | string;
}

export interface FormularyMedicationItem {
  id: string; // UUID
  name: string;
  generic_name: string;
  drug_class: string;
  strength: string;
  form: string;
  max_daily_dose_mg: number;
}

export interface CleanDiagnosticItem {
  rank: number;
  disease_name: string;
  icd10_code: string;
  confidence_tier: "HIGH" | "MODERATE" | "LOW" | string;
  raw_probability: number;
  key_supporting_factors: string[];
}

export interface HepaticRiskResult {
  model_id: string;
  status: "ACTIVE" | "SUPPRESSED_OOD_FEBRILE" | "ERROR" | string;
  is_ood_suppressed: boolean;
  explanation: string;
  chronic_risk_probability: number | null;
  risk_tier: string;
  key_supporting_factors: string[];
}

export interface DoctorWorkbenchData {
  patient_id: string;
  prediction_id: string | null;
  latest_prediction_id: string | null;
  doctor_id: string;
  is_break_glass: boolean;
  break_glass_reason: string | null;
  status: "ready" | "in_progress" | string;
  patient_profile: DoctorPatientProfile;
  latest_vitals: DoctorVitalsRecord | null;
  allergies: DoctorAllergyItem[];
  lab_results: DoctorLabResultItem[];
  symptoms: DoctorSymptomItem[];
  diagnoses: DoctorDiagnosisItem[];
  prescriptions: DoctorPrescriptionItem[];
  formulary_medications: FormularyMedicationItem[];
  clean_diagnostics: CleanDiagnosticItem[];
  clean_hepatic_risk?: HepaticRiskResult | null;
  plt_val?: number | null;
  alt_val?: number | null;
  key_factors?: string[];
}

// ----------------------------------------------------------------------------
// 3. ML-1 Symptom Classifier & TreeSHAP Types (POST /api/v1/ai/ml/symptom-predict)
// ----------------------------------------------------------------------------

export interface SymptomShapContribution {
  symptom: string;
  present: number;
  delta_log_odds: number;
}

export interface DiseasePredictionCandidate {
  disease: string;
  display_name?: string | null;
  icd10_code: string;
  class_index: number;
  probability: number;
  base_expected_log_odds: number;
  shap_log_odds_contributions: SymptomShapContribution[];
}

export interface ML1SymptomPredictionOutput {
  model_id: string;
  num_features: number;
  num_classes: number;
  symptom_dropout_rate: number;
  matched_symptoms: string[];
  unrecognized_symptoms: string[];
  top_predictions: DiseasePredictionCandidate[];
  resolved_from_vocab: string[];
  insufficient_symptom_context: boolean;
  specificity_warning: string | null;
  suggested_discriminating_symptoms?: string[];
  clinical_disclaimer: string;
}

export interface SymptomPredictRequest {
  symptoms: string[];
  top_k?: number;
  apply_inference_dropout?: boolean;
}

// ----------------------------------------------------------------------------
// 4. Physician Prediction Review & Sign-Off (POST /api/v1/doctor/predictions/{id}/review)
// ----------------------------------------------------------------------------

export interface PredictionReviewRequest {
  patient_id: string; // UUID
  action: "APPROVE" | "MODIFY" | "REJECT";
  diagnosis_code: string; // ICD-10
  diagnosis_name: string;
  review_notes?: string | null;
}

export interface PredictionReviewResponse {
  status: "signed_off" | "rejected" | string;
  action: "APPROVE" | "MODIFY" | "REJECT";
  prediction_id: string;
  diagnosis_id?: string | null;
  diagnosis_code: string;
  diagnosis_name: string;
  is_idempotent: boolean;
}

// ----------------------------------------------------------------------------
// 5. LLM Prescription Parsing (POST /api/v1/ai/llm/parse-prescription)
// ----------------------------------------------------------------------------

export interface LLMStructuredRequest {
  prompt: string;
  patient_id?: string;
  patient_pii?: Record<string, any> | null;
  requested_provider?: "ollama" | "deepseek" | "openai" | string;
  purpose?: string;
}

export interface ParsedPrescriptionItem {
  raw_drug_mention: string;
  matched_medication_id?: string | null;
  dose_mg_per_administration: number;
  doses_per_day: number;
  frequency_label: string; // "OD" | "BD" | "TDS" | "QID" | "SOS" | string
  duration_days: number;
  route: "ORAL" | "IV" | "IM" | "TOPICAL" | "INHALATION" | string;
  instructions?: string;
}

export interface DoctorPrescriptionStructuredOutput {
  medications: ParsedPrescriptionItem[];
  non_pharmacological_advice: string[];
  follow_up_days: number;
}

// ----------------------------------------------------------------------------
// 6. 6-Stage Fail-Closed Prescription Safety Gate
// ----------------------------------------------------------------------------

export interface RxDraftItem {
  raw_drug_mention: string;
  matched_medication_id: string; // UUID
  dose_mg_per_administration: number;
  doses_per_day: number;
  frequency_label: string;
  duration_days: number;
  route: string;
  instructions?: string;
}

export interface RecommendedAlternative {
  name: string;
  dosage: string;
  frequency: string;
  route: string;
  duration: string;
  rationale: string;
  matched_medication_id?: string;
}

export interface SafetyAlert {
  stage: number; // 1 to 6
  alert_type:
    | "FORMULARY_UNMAPPED"
    | "DIRECT_DRUG_ALLERGY"
    | "DRUG_CLASS_ALLERGY"
    | "DRUG_DRUG_INTERACTION"
    | "DUPLICATE_CLASS_THERAPY"
    | "DUPLICATE_MEDICATION"
    | "MAX_DAILY_DOSE_EXCEEDED"
    | "DRUG_DISEASE_CONTRAINDICATION"
    | "DRUG_LAB_CONTRAINDICATION"
    | string;
  severity: "mild" | "moderate" | "severe" | "contraindicated";
  title: string;
  description: string;
  clinical_rationale?: string | null;
  management_recommendation?: string | null;
  blocks_commit: boolean;
  offending_drug_id?: string | null;
  offending_drug_name?: string | null;
  recommended_alternatives?: RecommendedAlternative[];
}

export interface RxSafetyValidationResult {
  is_commit_blocked: boolean;
  has_unmapped_formulary_lock: boolean;
  requires_override: boolean;
  alerts: SafetyAlert[];
  summary: string;
}

export interface PrescriptionCommitRequest {
  patient_id: string; // UUID
  medical_record_id?: string | null;
  items: RxDraftItem[];
  candidate_diagnoses?: string[];
  override_reason?: string | null;
}

export interface PrescriptionCommitResponse {
  status: "committed" | string;
  prescription_ids: string[];
  alerts_triggered_count: number;
  overridden_alerts_count: number;
  summary: string;
}

// ----------------------------------------------------------------------------
// 7. Positive Indication Concordance Advisory (POST /api/v1/doctor/prescriptions/indication-advisory)
// ----------------------------------------------------------------------------

export interface IndicationAdvisoryItem {
  medication_id: string;
  medication_name: string;
  drug_class: string;
  concordance_status:
    | "CONCORDANT"
    | "MISMATCH_ADVISORY"
    | "NO_DIAGNOSIS_DOCUMENTED"
    | "needs_human_source"
    | string;
  severity: "info" | "moderate" | "warning" | string;
  blocks_commit: boolean;
  documented_icd10_codes: string[];
  expected_indication_summary: string;
  advisory_message: string;
}

export interface IndicationAdvisoryResult {
  patient_id: string;
  evaluated_items_count: number;
  mismatch_count: number;
  needs_human_source_count: number;
  advisories: IndicationAdvisoryItem[];
  summary: string;
}

// ----------------------------------------------------------------------------
// 8. DL-1 Chest X-Ray & Grad-CAM (POST /api/v1/ai/dl/chest-xray)
// ----------------------------------------------------------------------------

export interface FindingItem {
  finding: string;
  probability: number;
  significance: "HIGH" | "MODERATE" | "LOW" | string;
}

export interface DL1ChestXRayOutput {
  prediction: "NORMAL" | "PNEUMONIA" | string;
  confidence: number;
  probabilities: {
    NORMAL: number;
    PNEUMONIA: number;
  };
  findings: FindingItem[];
  overlay_path: string;
  heatmap_overlay_path?: string;
  gradcam_base64?: string | null;
  model_version?: string;
  device?: string;
  synthetic_fallback?: boolean;
}

export interface ChestXRayAnalysisRequest {
  image_id: string; // UUID
  save_overlay?: boolean;
}

// ----------------------------------------------------------------------------
// 9. Structured Doctor SOAP Note (POST /api/v1/doctor/patients/{id}/soap-compiler)
// ----------------------------------------------------------------------------

export interface StructuredDifferentialCandidate {
  condition_name: string;
  icd10_code: string;
  likelihood: "HIGH" | "MODERATE" | "LOW" | string;
  supporting_clinical_evidence: string;
}

export interface StructuredDoctorSOAP {
  subjective_summary: string;
  objective_synthesis: string;
  differential_diagnoses: StructuredDifferentialCandidate[];
  recommended_confirmative_tests: string[];
  icmr_aligned_care_plan: string[];
  verified_protocol_id: string;
}

// ----------------------------------------------------------------------------
// 10. CPOE Physician Orders (GET/POST /api/v1/doctor/patients/{id}/orders)
// ----------------------------------------------------------------------------

export type OrderType = "LAB_TEST" | "IMAGING" | "NURSING_CARE";
export type OrderUrgency = "STAT" | "URGENT" | "ROUTINE";
export type OrderStatus = "PENDING" | "IN_PROGRESS" | "COMPLETED" | "DISCONTINUED";

export interface PhysicianOrderCreateRequest {
  order_type: OrderType;
  order_code: string;
  order_title: string;
  clinical_instructions?: string;
  urgency?: OrderUrgency;
  idempotency_key?: string;
}

export interface PhysicianOrderResponse {
  id: string; // UUID
  patient_id: string;
  doctor_id: string;
  order_type: OrderType;
  order_code: string;
  order_title: string;
  clinical_instructions?: string | null;
  urgency: OrderUrgency;
  status: OrderStatus;
  ordered_at: string;
  completed_at?: string | null;
  discontinued_at?: string | null;
  discontinue_reason?: string | null;
}

export interface PhysicianOrderDiscontinueRequest {
  discontinue_reason: string;
}

// Validated Order Catalog based on backend ORDER_CODE_CATALOG
export const ORDER_CODE_CATALOG = {
  LAB_TEST: [
    { code: "PLT", title: "Platelet Count (CBC/PLT)" },
    { code: "777-3", title: "Platelet Count LOINC (777-3)" },
    { code: "ALT", title: "Alanine Aminotransferase (ALT/SGPT)" },
    { code: "1742-6", title: "ALT LOINC (1742-6)" },
    { code: "AST", title: "Aspartate Aminotransferase (AST/SGOT)" },
    { code: "1920-8", title: "AST LOINC (1920-8)" },
    { code: "TBIL", title: "Total Bilirubin (TBIL)" },
    { code: "1975-2", title: "Total Bilirubin LOINC (1975-2)" },
    { code: "CREAT", title: "Serum Creatinine" },
    { code: "2160-0", title: "Serum Creatinine LOINC (2160-0)" },
    { code: "CBC", title: "Complete Blood Count" },
    { code: "CMP", title: "Comprehensive Metabolic Panel" },
    { code: "BMP", title: "Basic Metabolic Panel" },
    { code: "WBC", title: "White Blood Cell Count" },
    { code: "HGB", title: "Hemoglobin" },
    { code: "HCT", title: "Hematocrit" },
    { code: "BUN", title: "Blood Urea Nitrogen" },
    { code: "GLUCOSE", title: "Blood Glucose (Fasting/Random)" },
    { code: "ELECTROLYTES", title: "Serum Electrolytes (Na/K/Cl)" },
    { code: "CRP", title: "C-Reactive Protein" },
    { code: "TROPONIN", title: "High-Sensitivity Troponin" },
    { code: "D_DIMER", title: "D-Dimer Quantitative" },
  ],
  IMAGING: [
    { code: "CR", title: "Chest Radiograph (PA/AP)" },
    { code: "CHEST_XRAY", title: "Chest X-Ray 2-View" },
    { code: "XRAY_CHEST_2D", title: "Chest X-Ray Digital 2D" },
    { code: "CXR", title: "Chest X-Ray Standard" },
  ],
  NURSING_CARE: [
    { code: "NEWS2_FREQ", title: "NEWS2 Monitoring Frequency" },
    { code: "FLUID_BAL", title: "Strict Fluid Balance (Input/Output)" },
    { code: "O2_TITRATION", title: "Oxygen Titration per Target SpO2" },
    { code: "WOUND_DRESSING", title: "Aseptic Wound Dressing" },
    { code: "NEURO_CHECK", title: "Neurological Observation Checks (GCS)" },
    { code: "GLUCOSE_CHECK", title: "Capillary Blood Glucose Checks" },
    { code: "FALL_PRECAUTIONS", title: "High Fall Risk Precautions" },
    { code: "IV_ACCESS", title: "Maintain Patent Peripheral IV Line" },
    { code: "BEDREST", title: "Complete Bed Rest with DVT Prophylaxis" },
  ],
} as const;

export const ALL_VALID_ORDER_CODES = [
  ...ORDER_CODE_CATALOG.LAB_TEST.map((c) => c.code),
  ...ORDER_CODE_CATALOG.IMAGING.map((c) => c.code),
  ...ORDER_CODE_CATALOG.NURSING_CARE.map((c) => c.code),
];
