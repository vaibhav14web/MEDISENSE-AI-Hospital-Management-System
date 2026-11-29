// ============================================================================
// MediSense (AI-HMS) — Phase 2 Patient Portal TypeScript Interfaces
// File: frontend/src/types/patient.ts
//
// Strictly aligns with PostgreSQL 18 schemas & FastAPI models:
// - BOLA self-scoping (/api/v1/patient/me/*)
// - Zero Probabilities Invariant (CLIN-002)
// - NEWS2 (RCP 7-parameter score with total_score)
// - 90-day booking horizon & UUID v4 idempotency
// ============================================================================

export type ClinicalRole = "PATIENT" | "DOCTOR" | "NURSE" | "ADMIN";
export type TriageUrgency = "ROUTINE" | "SOON" | "MODERATE" | "URGENT" | "EMERGENCY";

export type ConversationalTriageStatus =
  | "IN_PROGRESS"
  | "ASSESSMENT_READY"
  | "EMERGENCY"
  | "EMERGENCY_PERSISTENCE_FAILED"
  | "MODEL_UNAVAILABLE";

export type TriageAssessmentSource =
  | "AI_LLM3_STRUCTURED"
  | "DETERMINISTIC_EMERGENCY_CIRCUIT_BREAKER"
  | "MODEL_UNAVAILABLE";

// ----------------------------------------------------------------------------
// 1. Patient Profile & Overview
// ----------------------------------------------------------------------------

export interface PatientProfile {
  patient_id: string; // UUID
  first_name: string;
  last_name: string | null;
  full_name: string;
  email: string;
  date_of_birth: string | null; // YYYY-MM-DD
  gender: string | null;
  blood_group: string | null;
  phone: string | null;
  address: string | null;
}

export interface News2ParameterScores {
  respiratory_rate: number;
  oxygen_saturation: number;
  supplemental_o2: number;
  systolic_bp: number;
  heart_rate: number;
  consciousness: number;
  temperature: number;
}

export interface News2Details {
  total_score: number; // NOTE: Backend field is total_score (0..20), not score
  risk_band: "LOW" | "LOW_MEDIUM" | "MEDIUM" | "HIGH" | "EMERGENCY";
  parameter_scores: News2ParameterScores;
  has_single_red_param: boolean;
  auto_escalate: boolean;
  clinical_action?: string;
  monitoring_frequency?: string;
  escalation_id: string | null;
}
export type News2ScoreResult = News2Details;
export type News2Scores = News2Details;

export interface VitalsRecord {
  id: string; // UUID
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
  bmi: number | null;
  recorded_at: string | null; // ISO 8601
  news2: News2Details;
}
export type LatestVitals = VitalsRecord;

export interface LabResultItem {
  id: string;
  test_name: string;
  test_code: string;
  result_value: string;
  numeric_value: number | null;
  unit: string;
  reference_range: string;
  abnormal_flag: boolean;
  performed_at: string | null; // ISO 8601
}

export interface VerifiedDiagnosisItem {
  id: string;
  diagnosis_code: string;
  coding_system: string;
  diagnosis_name: string;
  description: string;
  status: string;
  diagnosed_at: string | null; // ISO 8601
  doctor_name: string;
}

export interface ActivePrescriptionItem {
  id: string;
  medication_name: string;
  generic_name: string;
  drug_class: string;
  dosage: string;
  frequency: string;
  route: string;
  duration: string;
  instructions: string;
  start_date: string | null; // YYYY-MM-DD
  status: string;
}

export interface ActiveAllergyItem {
  id: string;
  allergen: string;
  allergen_type: string;
  drug_class: string | null;
  severity: "mild" | "moderate" | "severe" | "life_threatening" | string;
  reaction: string;
}

export interface ActiveEmergencyEscalation {
  id: string;
  triggered_by_rule: string;
  urgency_level: "EMERGENCY" | string;
  status: "unacknowledged" | "acknowledged" | string;
  created_at: string | null; // ISO 8601
}

export interface AppointmentItem {
  id: string;
  scheduled_at: string | null; // ISO 8601
  status: "scheduled" | "confirmed" | "completed" | "cancelled" | "no_show" | string;
  reason: string;
  doctor_name: string;
  specialization: string;
  department_name: string;
}
export type PatientAppointmentItem = AppointmentItem;

export interface AvailableDoctorItem {
  id: string;
  name: string;
  specialization: string;
  department_name: string;
}
export type AvailableDoctor = AvailableDoctorItem;

export interface UploadedDocumentItem {
  id: string;
  image_type: string;
  modality: string;
  file_uri: string;
  file_format: string;
  file_size_bytes: number;
  uploaded_at: string | null; // ISO 8601
  metadata: {
    original_filename?: string;
    document_type?: string;
    notes?: string;
    [key: string]: any;
  };
}
export type UploadedDocumentRecord = UploadedDocumentItem;

export interface PatientOverview {
  patient_id: string;
  status: string;
  bola_enforced: boolean;
  profile: PatientProfile | null;
  latest_vitals: VitalsRecord | null;
  lab_results: LabResultItem[];
  verified_diagnoses: VerifiedDiagnosisItem[];
  active_prescriptions: ActivePrescriptionItem[];
  active_allergies: ActiveAllergyItem[];
  active_emergency_escalation: ActiveEmergencyEscalation | null;
  appointments: AppointmentItem[];
  available_doctors: AvailableDoctorItem[];
  uploaded_documents: UploadedDocumentItem[];
}
export type PatientOverviewResponse = PatientOverview;

// ----------------------------------------------------------------------------
// 2. AI Triage Interfaces
// ----------------------------------------------------------------------------

export interface QuickReplyChip {
  id: string;
  label: string;
}

export interface TriageAssessment {
  recommended_department: string;
  suggested_doctor_type: string;
  urgency: "ROUTINE" | "MODERATE" | "URGENT" | "EMERGENCY";
  friendly_guidance: string;
  recommended_action: "BOOK_OPD" | "GO_TO_CASUALTY" | string;
}

export interface HydratedCitationRef {
  document_id: string;
  source: string;
  focus: string;
  excerpt: string;
  relevance_score?: number;
}
export type TriageSourceCitation = HydratedCitationRef;

export interface TriageMessageRequest {
  session_id?: string;
  message: string;
  selected_chip_id?: string;
  patient_id?: string;
  requested_provider?: "ollama" | "gemini";
}
export type ConversationalTriageRequest = TriageMessageRequest;

export interface TriageMessageResponse {
  session_id: string;
  status: ConversationalTriageStatus;
  assessment_source: TriageAssessmentSource;
  ai_assessment_available: boolean;
  escalation_persisted: boolean;
  escalation_status: "NONE" | "COMMITTED" | "PERSISTENCE_FAILED";
  escalation_id: string | null;
  persistence_error?: string | null;
  clinician_notification_status: "NONE" | "COMMITTED_TO_NURSE_QUEUE" | "NOTIFICATION_FAILED";
  ambulance_dispatch_status: "NONE" | "CONTACT_PROVIDED" | "DISPATCHED";
  assistant_message: string;
  quick_reply_chips: QuickReplyChip[];
  assessment: TriageAssessment | null;
  emergency_contacts?: Record<string, string> | null;
  symptoms: string[];
  self_care_precautions: string[];
  red_flag_watch_signs: string[];
  cited_sources: HydratedCitationRef[];
}
export type ConversationalTriageResponse = TriageMessageResponse;

// ----------------------------------------------------------------------------
// 3. Appointment Slot Discovery & Booking Interfaces
// ----------------------------------------------------------------------------

export interface DoctorTimeSlot {
  start_at_utc: string; // ISO 8601
  end_at_utc: string;   // ISO 8601
  start_local: string;  // "09:00"
  end_local: string;    // "09:20"
  duration_minutes: number;
  is_available: boolean;
  unavailable_reason: "PAST" | "BOOKED" | null;
}
export type DoctorAvailabilitySlot = DoctorTimeSlot;

export interface DoctorAvailabilityResponse {
  doctor_id: string;
  doctor_name: string;
  specialization: string;
  date: string; // "YYYY-MM-DD"
  timezone: string; // "Asia/Kolkata"
  total_slots: number;
  available_count: number;
  slots: DoctorTimeSlot[];
}

export interface AppointmentCreateRequest {
  doctor_id?: string;
  scheduled_at?: string; // ISO 8601 string
  reason?: string;
  notes?: string;
  idempotency_key?: string; // UUID v4
}
export type PatientAppointmentCreateRequest = AppointmentCreateRequest;

export interface AppointmentCreateResponse {
  id: string;
  patient_id: string;
  doctor_id: string;
  scheduled_at: string;
  scheduled_end_at: string;
  duration_minutes: number;
  status: "scheduled";
  reason: string;
}
export type PatientAppointmentCreateResponse = AppointmentCreateResponse;

export interface AppointmentRescheduleRequest {
  scheduled_at: string; // ISO 8601
  reason?: string;
  idempotency_key?: string; // UUID v4
}
export type PatientAppointmentRescheduleRequest = AppointmentRescheduleRequest;

export interface AppointmentRescheduleResponse {
  id: string;
  patient_id: string;
  doctor_id: string;
  scheduled_at: string;
  scheduled_end_at: string;
  duration_minutes: number;
  status: "scheduled";
  reason: string;
  message?: string;
}
export type PatientAppointmentRescheduleResponse = AppointmentRescheduleResponse;

export interface AppointmentCancelRequest {
  reason?: string;
}
export type PatientAppointmentCancelRequest = AppointmentCancelRequest;

export interface AppointmentCancelResponse {
  id: string;
  status: "cancelled";
  message: string;
}
export type PatientAppointmentCancelResponse = AppointmentCancelResponse;

// ----------------------------------------------------------------------------
// 4. Cloud Consent & Document Upload Interfaces
// ----------------------------------------------------------------------------

export interface CloudConsentStatusResponse {
  id?: string;
  patient_id: string;
  provider: "gemini" | "cloud_llm" | string;
  purpose?: string;
  status: "GRANTED" | "REVOKED" | "NOT_CONFIGURED" | string;
  consent_policy_version?: string;
  granted_at?: string | null;
  revoked_at?: string | null;
  is_active: boolean;
}
export type PatientCloudConsentStatus = CloudConsentStatusResponse;

export interface CloudConsentGrantRequest {
  provider?: "gemini" | "cloud_llm" | string;
  purpose?: "CLINICAL_TRIAGE" | "CLINICAL_SUMMARY" | "ALL_PURPOSES";
  consent_policy_version?: "v1.0-comprehensive" | "v1.0" | string;
  explicit_consent_given: boolean; // Must be true
}
export type PatientCloudConsentRequest = CloudConsentGrantRequest;

export interface CloudConsentRevokeRequest {
  provider?: "gemini" | "cloud_llm" | string;
}
export type PatientCloudConsentRevokeRequest = CloudConsentRevokeRequest;

export interface DocumentUploadRequest {
  document_name: string;
  document_type?: "Prescription" | "Lab Report" | "Discharge Summary" | "Clinical Record" | "Imaging" | "Other";
  file_format?: "PDF" | "PNG" | "JPEG" | "JPG";
  file_size_bytes?: number;
  data_base64: string;
  notes?: string;
}
export type UploadDocumentRequest = DocumentUploadRequest;

export interface DocumentUploadResponse {
  status: "success";
  document_id: string;
  document_name: string;
  document_type: string;
  file_format: string;
  file_size_bytes: number;
  uploaded_at: string;
}
export type UploadDocumentResponse = DocumentUploadResponse;
