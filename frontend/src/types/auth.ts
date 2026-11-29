// ============================================================================
// MediSense (AI-HMS) Frontend Core API & Auth Interfaces
// ============================================================================

export type ClinicalRole = "PATIENT" | "DOCTOR" | "NURSE" | "ADMIN";

export interface UserSummary {
  id: string; // UUID
  email: string;
  first_name: string;
  last_name: string | null;
  role: ClinicalRole;
  patient_id: string | null; // UUID
  doctor_id: string | null;  // UUID
  is_active: boolean;
}

export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
  expires_in: number; // 900 seconds (15 min)
  user: UserSummary;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface PatientDocumentUpload {
  document_name: string;
  document_type: "Prescription" | "Lab Report" | "Discharge Summary" | "Clinical Record" | "Imaging" | "Other";
  file_format: "PDF" | "PNG" | "JPEG" | "JPG";
  file_size_bytes?: number;
  data_base64?: string;
  notes?: string;
}

export interface PatientRegisterRequest {
  first_name: string;
  last_name: string;
  email: string;
  password: string;
  phone: string;
  date_of_birth?: string; // YYYY-MM-DD
  gender?: string;        // "Male" | "Female" | "Other"
  blood_group?: string;   // "O+", "A+", etc.
  address?: string;
  emergency_contact_name?: string;
  emergency_contact_phone?: string;
  initial_allergies?: string[];
  chronic_conditions?: string[];
  uploaded_documents?: PatientDocumentUpload[];
}

export interface RefreshTokenRequest {
  refresh_token?: string;
}

// ----------------------------------------------------------------------------
// Safety & Error Types
// ----------------------------------------------------------------------------

export interface PydanticValidationErrorItem {
  loc: (string | number)[];
  msg: string;
  type: string;
}

export interface RecommendedAlternative {
  medication_id?: string;
  name: string;
  dosage?: string;
  frequency?: string;
  route?: string;
  duration?: string;
  rationale: string;
}

export interface SafetyAlertItem {
  stage: number;
  alert_type: string;
  severity: "mild" | "moderate" | "severe" | "contraindicated";
  title: string;
  description: string;
  clinical_rationale?: string;
  management_recommendation?: string;
  blocks_commit: boolean;
  offending_drug_id?: string;
  offending_drug_name?: string;
  recommended_alternatives?: RecommendedAlternative[];
}

export interface StructuredErrorPayload {
  error?: string;
  code?: string;
  message?: string;
  alerts?: SafetyAlertItem[];
  escalation_id?: string;
  persistence_status?: string;
  requires_clinical_review?: boolean;
}

export class ApiError extends Error {
  status: number;
  code: string;
  alerts: SafetyAlertItem[];
  isFailClosed503: boolean;
  isSafetyConflict409: boolean;
  isValidation422: boolean;
  rawDetail: string | StructuredErrorPayload | PydanticValidationErrorItem[];

  constructor(status: number, detail: any) {
    let msg = "An unexpected error occurred.";
    let code = `HTTP_${status}`;
    let alerts: SafetyAlertItem[] = [];

    if (typeof detail === "string") {
      msg = detail;
      code = detail.split(":")[0]?.trim() || code;
    } else if (Array.isArray(detail)) {
      // Pydantic validation items
      msg = detail.map((d: any) => `${d.loc?.join(".") || "field"}: ${d.msg}`).join("; ");
      code = "VALIDATION_ERROR";
    } else if (typeof detail === "object" && detail !== null) {
      msg = detail.message || detail.error || detail.code || JSON.stringify(detail);
      code = detail.code || detail.error || code;
      if (Array.isArray(detail.alerts)) {
        alerts = detail.alerts;
      }
    }

    super(msg);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.alerts = alerts;
    this.rawDetail = detail;
    this.isFailClosed503 = status === 503;
    this.isSafetyConflict409 = status === 409;
    this.isValidation422 = status === 422;
  }
}
