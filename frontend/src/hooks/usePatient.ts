// ============================================================================
// MediSense (AI-HMS) — Phase 2 Patient Portal React Query Hooks
// File: frontend/src/hooks/usePatient.ts
// ============================================================================

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api-client";
import type {
  PatientOverview,
  DoctorAvailabilityResponse,
  TriageMessageRequest,
  TriageMessageResponse,
  AppointmentCreateRequest,
  AppointmentCreateResponse,
  AppointmentRescheduleRequest,
  AppointmentRescheduleResponse,
  AppointmentCancelResponse,
  CloudConsentStatusResponse,
  CloudConsentGrantRequest,
  DocumentUploadRequest,
  DocumentUploadResponse,
} from "@/types/patient";

// ----------------------------------------------------------------------------
// 1. Patient Clinical Overview
// ----------------------------------------------------------------------------

export function usePatientOverview() {
  return useQuery<PatientOverview>({
    queryKey: ["patient", "overview"],
    queryFn: () => api.get<PatientOverview>("/patient/me/overview"),
    staleTime: 30_000,
  });
}

// ----------------------------------------------------------------------------
// 2. AI Conversational Triage
// ----------------------------------------------------------------------------

export function useTriageMessage() {
  const queryClient = useQueryClient();
  return useMutation<TriageMessageResponse, Error, TriageMessageRequest>({
    mutationFn: (payload) =>
      api.post<TriageMessageResponse>("/patient/me/triage/message", payload),
    onSuccess: (data) => {
      // If triage triggered emergency escalation, refresh overview to update active emergency banner
      if (data.status === "EMERGENCY" || data.escalation_persisted) {
        queryClient.invalidateQueries({ queryKey: ["patient", "overview"] });
      }
    },
  });
}

// Alias for convenience
export const useConversationalTriage = useTriageMessage;

// ----------------------------------------------------------------------------
// 3. Doctor Availability Slots (90-Day Window)
// ----------------------------------------------------------------------------

export function useDoctorAvailability(doctorId: string | undefined, date: string | undefined) {
  return useQuery<DoctorAvailabilityResponse>({
    queryKey: ["patient", "doctor-availability", doctorId, date],
    queryFn: () =>
      api.get<DoctorAvailabilityResponse>(`/patient/doctors/${doctorId}/availability`, {
        params: { date },
      }),
    enabled: Boolean(doctorId && date),
  });
}

// ----------------------------------------------------------------------------
// 4. Appointment Booking (Idempotent UUID v4)
// ----------------------------------------------------------------------------

export function useBookAppointment() {
  const queryClient = useQueryClient();
  return useMutation<AppointmentCreateResponse, Error, AppointmentCreateRequest>({
    mutationFn: (payload) => {
      const idempotencyKey = payload.idempotency_key || crypto.randomUUID();
      return api.post<AppointmentCreateResponse>(
        "/patient/me/appointments",
        { ...payload, idempotency_key: idempotencyKey },
        {
          headers: { "X-Idempotency-Key": idempotencyKey },
        }
      );
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["patient", "overview"] });
      queryClient.invalidateQueries({ queryKey: ["patient", "doctor-availability"] });
    },
  });
}

// ----------------------------------------------------------------------------
// 5. Appointment Reschedule (Idempotent UUID v4)
// ----------------------------------------------------------------------------

export function useRescheduleAppointment() {
  const queryClient = useQueryClient();
  return useMutation<
    AppointmentRescheduleResponse,
    Error,
    { appointmentId: string; payload: AppointmentRescheduleRequest }
  >({
    mutationFn: ({ appointmentId, payload }) => {
      const idempotencyKey = payload.idempotency_key || crypto.randomUUID();
      return api.post<AppointmentRescheduleResponse>(
        `/patient/me/appointments/${appointmentId}/reschedule`,
        { ...payload, idempotency_key: idempotencyKey },
        {
          headers: { "X-Idempotency-Key": idempotencyKey },
        }
      );
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["patient", "overview"] });
      queryClient.invalidateQueries({ queryKey: ["patient", "doctor-availability"] });
    },
  });
}

// ----------------------------------------------------------------------------
// 6. Appointment Cancel
// ----------------------------------------------------------------------------

export function useCancelAppointment() {
  const queryClient = useQueryClient();
  return useMutation<
    AppointmentCancelResponse,
    Error,
    { appointmentId: string; reason?: string }
  >({
    mutationFn: ({ appointmentId, reason }) =>
      api.post<AppointmentCancelResponse>(`/patient/me/appointments/${appointmentId}/cancel`, {
        reason: reason || "Cancelled by patient via Patient Portal",
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["patient", "overview"] });
      queryClient.invalidateQueries({ queryKey: ["patient", "doctor-availability"] });
    },
  });
}

// ----------------------------------------------------------------------------
// 7. Cloud LLM Consent Management
// ----------------------------------------------------------------------------

export function useCloudConsent(provider: string = "gemini") {
  const queryClient = useQueryClient();

  const consentQuery = useQuery<CloudConsentStatusResponse>({
    queryKey: ["patient", "consent", provider],
    queryFn: () =>
      api.get<CloudConsentStatusResponse>("/patient/me/consent/cloud", {
        params: { provider },
      }),
  });

  const grantMutation = useMutation<CloudConsentStatusResponse, Error, CloudConsentGrantRequest | void>({
    mutationFn: (payload) => {
      const body: CloudConsentGrantRequest = {
        provider: payload?.provider || provider,
        purpose: payload?.purpose || "ALL_PURPOSES",
        consent_policy_version: payload?.consent_policy_version || "v1.0-comprehensive",
        explicit_consent_given: true,
      };
      return api.post<CloudConsentStatusResponse>("/patient/me/consent/cloud", body);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["patient", "consent", provider] });
    },
  });

  const revokeMutation = useMutation<{ status: string; revoked_count?: number }, Error, { provider?: string } | void>({
    mutationFn: (payload) =>
      api.post<{ status: string; revoked_count?: number }>("/patient/me/consent/cloud/revoke", {
        provider: payload?.provider || provider,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["patient", "consent", provider] });
    },
  });

  return {
    consentQuery,
    grantMutation,
    revokeMutation,
    // Convenience aliases
    data: consentQuery.data,
    isLoading: consentQuery.isLoading,
    isError: consentQuery.isError,
    error: consentQuery.error,
    grantConsent: grantMutation.mutateAsync,
    revokeConsent: revokeMutation.mutateAsync,
  };
}

export function useGrantCloudConsent(provider: string = "gemini") {
  const queryClient = useQueryClient();
  return useMutation<CloudConsentStatusResponse, Error, CloudConsentGrantRequest | void>({
    mutationFn: (payload) => {
      const body: CloudConsentGrantRequest = {
        provider: payload?.provider || provider,
        purpose: payload?.purpose || "ALL_PURPOSES",
        consent_policy_version: payload?.consent_policy_version || "v1.0-comprehensive",
        explicit_consent_given: true,
      };
      return api.post<CloudConsentStatusResponse>("/patient/me/consent/cloud", body);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["patient", "consent", provider] });
    },
  });
}

export function useRevokeCloudConsent(provider: string = "gemini") {
  const queryClient = useQueryClient();
  return useMutation<{ status: string; revoked_count?: number }, Error, { provider?: string } | void>({
    mutationFn: (payload) =>
      api.post<{ status: string; revoked_count?: number }>("/patient/me/consent/cloud/revoke", {
        provider: payload?.provider || provider,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["patient", "consent", provider] });
    },
  });
}

// ----------------------------------------------------------------------------
// 8. Clinical Document Upload (Base64 JSON)
// ----------------------------------------------------------------------------

export function useUploadDocument() {
  const queryClient = useQueryClient();
  return useMutation<DocumentUploadResponse, Error, DocumentUploadRequest>({
    mutationFn: (payload) =>
      api.post<DocumentUploadResponse>("/patient/me/documents", payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["patient", "overview"] });
    },
  });
}
