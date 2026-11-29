// ============================================================================
// MediSense (AI-HMS) — Phase 3 Doctor Dashboard React Query Hooks
// File: frontend/src/hooks/useDoctor.ts
//
// 13 typed hooks connecting to backend routes:
// 1.  useDoctorPatients: GET /api/v1/doctor/patients
// 2.  useDoctorWorkbench: GET /api/v1/doctor/patients/{id}/workbench
// 3.  useReviewPrediction: POST /api/v1/doctor/predictions/{id}/review
// 4.  usePreviewRxSafety: POST /api/v1/doctor/prescriptions/preview-safety
// 5.  useIndicationAdvisory: POST /api/v1/doctor/prescriptions/indication-advisory
// 6.  useCommitPrescription: POST /api/v1/doctor/prescriptions/commit
// 7.  useCompileSoap: POST /api/v1/doctor/patients/{id}/soap-compiler
// 8.  useDoctorOrders: GET /api/v1/doctor/patients/{id}/orders
// 9.  useCreateDoctorOrder: POST /api/v1/doctor/patients/{id}/orders
// 10. useDiscontinueDoctorOrder: POST /api/v1/doctor/orders/{id}/discontinue
// 11. usePredictSymptoms: POST /api/v1/ai/ml/symptom-predict
// 12. useParsePrescription: POST /api/v1/ai/llm/parse-prescription
// 13. useAnalyzeChestXRay: POST /api/v1/ai/dl/chest-xray
// ============================================================================

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api-client";
import type {
  DoctorQueueResponse,
  DoctorWorkbenchData,
  PredictionReviewRequest,
  PredictionReviewResponse,
  PrescriptionCommitRequest,
  PrescriptionCommitResponse,
  RxSafetyValidationResult,
  IndicationAdvisoryResult,
  StructuredDoctorSOAP,
  PhysicianOrderCreateRequest,
  PhysicianOrderResponse,
  PhysicianOrderDiscontinueRequest,
  SymptomPredictRequest,
  ML1SymptomPredictionOutput,
  LLMStructuredRequest,
  DoctorPrescriptionStructuredOutput,
  ChestXRayAnalysisRequest,
  DL1ChestXRayOutput,
} from "@/types/doctor";

// ----------------------------------------------------------------------------
// 1. Doctor Patients Roster (GET /api/v1/doctor/patients)
// ----------------------------------------------------------------------------

export interface DoctorPatientsParams {
  limit?: number;
  offset?: number;
}

export function useDoctorPatients(params?: DoctorPatientsParams) {
  return useQuery<DoctorQueueResponse>({
    queryKey: ["doctor", "patients", params?.limit ?? 50, params?.offset ?? 0],
    queryFn: () =>
      api.get<DoctorQueueResponse>("/doctor/patients", {
        params: {
          limit: params?.limit ?? 50,
          offset: params?.offset ?? 0,
        },
      }),
    staleTime: 15_000,
  });
}

// ----------------------------------------------------------------------------
// 2. Doctor Patient Workbench (GET /api/v1/doctor/patients/{id}/workbench)
// Supports optional X-Break-Glass-Reason clinical justification header
// ----------------------------------------------------------------------------

export function useDoctorWorkbench(patientId: string, breakGlassReason?: string | null) {
  return useQuery<DoctorWorkbenchData>({
    queryKey: ["doctor", "workbench", patientId, breakGlassReason || "standard"],
    queryFn: () => {
      const headers: Record<string, string> = {};
      if (breakGlassReason && breakGlassReason.trim().length > 0) {
        headers["X-Break-Glass-Reason"] = breakGlassReason.trim();
      }
      return api.get<DoctorWorkbenchData>(`/doctor/patients/${patientId}/workbench`, {
        headers,
      });
    },
    enabled: Boolean(patientId),
    staleTime: 30_000,
    retry: (failureCount, error: any) => {
      // Never retry 403 (out of scope break glass) or 404
      if (error?.status === 403 || error?.status === 404) return false;
      return failureCount < 2;
    },
  });
}

// ----------------------------------------------------------------------------
// 3. Physician Prediction Sign-Off (POST /api/v1/doctor/predictions/{id}/review)
// ----------------------------------------------------------------------------

export function useReviewPrediction(patientId: string) {
  const queryClient = useQueryClient();
  return useMutation<
    PredictionReviewResponse,
    Error,
    { predictionId: string; payload: PredictionReviewRequest }
  >({
    mutationFn: ({ predictionId, payload }) =>
      api.post<PredictionReviewResponse>(`/doctor/predictions/${predictionId}/review`, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["doctor", "workbench", patientId] });
    },
  });
}

// ----------------------------------------------------------------------------
// 4. 6-Stage Rx Safety Preview (POST /api/v1/doctor/prescriptions/preview-safety)
// Non-blocking evaluation
// ----------------------------------------------------------------------------

export function usePreviewRxSafety() {
  return useMutation<RxSafetyValidationResult, Error, PrescriptionCommitRequest>({
    mutationFn: (payload) =>
      api.post<RxSafetyValidationResult>("/doctor/prescriptions/preview-safety", payload),
  });
}

// ----------------------------------------------------------------------------
// 5. Positive Indication Advisory (POST /api/v1/doctor/prescriptions/indication-advisory)
// Non-blocking therapeutic concordance check
// ----------------------------------------------------------------------------

export function useIndicationAdvisory() {
  return useMutation<IndicationAdvisoryResult, Error, PrescriptionCommitRequest>({
    mutationFn: (payload) =>
      api.post<IndicationAdvisoryResult>("/doctor/prescriptions/indication-advisory", payload),
  });
}

// ----------------------------------------------------------------------------
// 6. Atomic Prescription Commit (POST /api/v1/doctor/prescriptions/commit)
// Re-executes 6 safety stages in DB transaction; writes overrides & audit logs
// ----------------------------------------------------------------------------

export function useCommitPrescription(patientId: string) {
  const queryClient = useQueryClient();
  return useMutation<PrescriptionCommitResponse, Error, PrescriptionCommitRequest>({
    mutationFn: (payload) =>
      api.post<PrescriptionCommitResponse>("/doctor/prescriptions/commit", payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["doctor", "workbench", patientId] });
    },
  });
}

// ----------------------------------------------------------------------------
// 7. Structured Doctor SOAP Compiler (POST /api/v1/doctor/patients/{id}/soap-compiler)
// Fail-closed deterministic synthesis with ICMR protocol grounding
// ----------------------------------------------------------------------------

export function useCompileSoap(patientId: string) {
  return useMutation<StructuredDoctorSOAP, Error, void>({
    mutationFn: () =>
      api.post<StructuredDoctorSOAP>(`/doctor/patients/${patientId}/soap-compiler`, {}),
  });
}

// ----------------------------------------------------------------------------
// 8. CPOE Physician Orders List (GET /api/v1/doctor/patients/{id}/orders)
// ----------------------------------------------------------------------------

export function useDoctorOrders(patientId: string) {
  return useQuery<PhysicianOrderResponse[]>({
    queryKey: ["doctor", "orders", patientId],
    queryFn: () =>
      api.get<PhysicianOrderResponse[]>(`/doctor/patients/${patientId}/orders`, {
        params: { limit: 50, offset: 0 },
      }),
    enabled: Boolean(patientId),
    staleTime: 10_000,
  });
}

// ----------------------------------------------------------------------------
// 9. Create CPOE Physician Order (POST /api/v1/doctor/patients/{id}/orders)
// ----------------------------------------------------------------------------

export function useCreateDoctorOrder(patientId: string) {
  const queryClient = useQueryClient();
  return useMutation<PhysicianOrderResponse, Error, PhysicianOrderCreateRequest>({
    mutationFn: (payload) =>
      api.post<PhysicianOrderResponse>(`/doctor/patients/${patientId}/orders`, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["doctor", "orders", patientId] });
      queryClient.invalidateQueries({ queryKey: ["doctor", "workbench", patientId] });
    },
  });
}

// ----------------------------------------------------------------------------
// 10. Discontinue Physician Order (POST /api/v1/doctor/orders/{id}/discontinue)
// ----------------------------------------------------------------------------

export function useDiscontinueDoctorOrder(patientId: string) {
  const queryClient = useQueryClient();
  return useMutation<
    PhysicianOrderResponse,
    Error,
    { orderId: string; payload: PhysicianOrderDiscontinueRequest }
  >({
    mutationFn: ({ orderId, payload }) =>
      api.post<PhysicianOrderResponse>(`/doctor/orders/${orderId}/discontinue`, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["doctor", "orders", patientId] });
    },
  });
}

// ----------------------------------------------------------------------------
// 11. ML-1 Symptom Prediction & TreeSHAP (POST /api/v1/ai/ml/symptom-predict)
// ----------------------------------------------------------------------------

export function usePredictSymptoms() {
  return useMutation<ML1SymptomPredictionOutput, Error, SymptomPredictRequest>({
    mutationFn: (payload) =>
      api.post<ML1SymptomPredictionOutput>("/ai/ml/symptom-predict", payload),
  });
}

// ----------------------------------------------------------------------------
// 12. Voice / NLP Prescription Parsing (POST /api/v1/ai/llm/parse-prescription)
// ----------------------------------------------------------------------------

export function useParsePrescription() {
  return useMutation<DoctorPrescriptionStructuredOutput, Error, LLMStructuredRequest>({
    mutationFn: (payload) =>
      api.post<DoctorPrescriptionStructuredOutput>("/ai/llm/parse-prescription", payload),
  });
}

// ----------------------------------------------------------------------------
// 13. DL-1 Chest X-Ray & Grad-CAM Analysis (POST /api/v1/ai/dl/chest-xray)
// ----------------------------------------------------------------------------

export function useAnalyzeChestXRay() {
  return useMutation<DL1ChestXRayOutput, Error, ChestXRayAnalysisRequest>({
    mutationFn: (payload) =>
      api.post<DL1ChestXRayOutput>("/ai/dl/chest-xray", payload),
  });
}

// ----------------------------------------------------------------------------
// 14. Server-Side Offline Whisper Clinical STT (POST /api/v1/ai/voice/transcribe)
// ----------------------------------------------------------------------------

export interface VoiceTranscriptionResult {
  transcript: string;
  detected_language: string;
  language_probability: number;
  duration_seconds: number;
  no_speech_detected: boolean;
  segments_count: number;
  model_version: string;
  device: string;
  human_review_required: boolean;
  clinical_disclaimer: string;
}

export function useTranscribeVoiceAudio() {
  return useMutation<
    VoiceTranscriptionResult,
    Error,
    { audioBlob: Blob; filename?: string; language?: string }
  >({
    mutationFn: ({ audioBlob, filename = "dictation.webm", language = "auto" }) => {
      const formData = new FormData();
      formData.append("audio", audioBlob, filename);
      formData.append("language", language);
      return api.post<VoiceTranscriptionResult>("/ai/voice/transcribe", formData);
    },
  });
}

// ----------------------------------------------------------------------------
// 15. ML-1B Expanded 209-Disease Differential (POST /api/v1/ai/ml/expanded-differential)
// ----------------------------------------------------------------------------

export interface ExpandedDiseaseCandidate {
  disease_name: string;
  icd10_code: string;
  umls_cui: string;
  urgency_tier: "EMERGENCY" | "URGENT" | "ROUTINE" | "needs_human_source";
  match_strength: "HIGH" | "MODERATE" | "LOW";
  idf_relevance_score: number;
  matched_symptoms: string[];
  discriminating_followup_symptoms: string[];
  data_sources: string[];
}

export interface ExpandedDifferentialOutput {
  engine_id: string;
  catalog_disease_count: number;
  dataset_sources: string[];
  normalized_input_symptoms: string[];
  insufficient_symptom_context: boolean;
  specificity_warning?: string | null;
  possible_causes: ExpandedDiseaseCandidate[];
  clinical_disclaimer: string;
}

export function useExpandedDifferential() {
  return useMutation<
    ExpandedDifferentialOutput,
    Error,
    { symptoms: string[]; top_k?: number }
  >({
    mutationFn: (payload) =>
      api.post<ExpandedDifferentialOutput>("/ai/ml/expanded-differential", payload),
  });
}

// ----------------------------------------------------------------------------
// 16. DL-2 Multi-Modality Medical Imaging (POST /api/v1/ai/imaging/analyze)
// ----------------------------------------------------------------------------

export type ImagingModalityType = "chest_xray" | "skin_cancer" | "brain_mri";

export interface MultiModalityImagingFinding {
  finding: string;
  raw_label: string;
  score: number;
  category: string;
  significance: string;
}

export interface MultiModalityImagingResult {
  modality: string;
  possible_primary_finding: string;
  urgency: string;
  recommended_specialist_action: string;
  possible_findings: MultiModalityImagingFinding[];
  patient_safe_summary: string;
  clinical_disclaimer: string;
  heatmap_base64?: string | null;
  heatmap_method?: string | null;
  model_source: string;
  device: string;
  synthetic_fallback: boolean;
}

export function useAnalyzeMultiModalityImaging() {
  return useMutation<
    MultiModalityImagingResult,
    Error,
    { modality: ImagingModalityType; file: File; generateHeatmap?: boolean }
  >({
    mutationFn: ({ modality, file, generateHeatmap = true }) => {
      const formData = new FormData();
      formData.append("modality", modality);
      formData.append("generate_heatmap", String(generateHeatmap));
      formData.append("image", file, file.name);
      return api.post<MultiModalityImagingResult>("/ai/imaging/analyze", formData);
    },
  });
}

// ----------------------------------------------------------------------------
// 17. Multimodal Clinical Fusion (POST /api/v1/ai/fusion/assess)
// ----------------------------------------------------------------------------

export interface FusedPossibleCause {
  possible_cause: string;
  icd10_code: string;
  urgency_tier: string;
  supporting_modalities: string[];
  concordance: "MULTI_MODAL_CONCORDANT" | "SINGLE_MODALITY";
  clinician_fusion_score: number;
  evidence_summary: string;
}

export interface MultimodalFusionResponse {
  engine_id: string;
  unified_urgency: "EMERGENCY" | "URGENT_ONCOLOGY_REFERRAL" | "URGENT" | "SOON" | "ROUTINE";
  emergency_circuit_breaker_triggered: boolean;
  triggered_red_flags: string[];
  modalities_evaluated: string[];
  fused_possible_causes: FusedPossibleCause[];
  cross_modal_clinical_notes: string[];
  recommended_clinical_action: string;
  patient_safe_summary: string;
  clinical_disclaimer: string;
  rag_guidelines: Array<{
    citation_code: string;
    source: string;
    focus: string;
    question: string;
    excerpt: string;
  }>;
}

export function useMultimodalClinicalFusion() {
  return useMutation<MultimodalFusionResponse, Error, Record<string, any>>({
    mutationFn: (payload) =>
      api.post<MultimodalFusionResponse>("/ai/fusion/assess", payload),
  });
}
