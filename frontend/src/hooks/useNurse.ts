"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api-client";
import type {
  EscalationAcknowledgeResponse,
  NurseLabsCreateRequest,
  NurseOrderItem,
  NurseOrdersQueueResponse,
  NurseQueueResponse,
  NurseSbarResponse,
  NurseVitalsCreateRequest,
  NurseVitalsCreateResponse,
} from "@/types/nurse";

export const NURSE_KEYS = {
  queue: ["nurse", "queue"] as const,
  orders: ["nurse", "orders"] as const,
};

export function useNurseQueue() {
  return useQuery<NurseQueueResponse>({
    queryKey: NURSE_KEYS.queue,
    queryFn: () => api.get<NurseQueueResponse>("/nurse/queue"),
    staleTime: 15_000,
  });
}

export function useNurseOrders() {
  return useQuery<NurseOrdersQueueResponse>({
    queryKey: NURSE_KEYS.orders,
    queryFn: () => api.get<NurseOrdersQueueResponse>("/nurse/orders"),
    staleTime: 15_000,
  });
}

export function useAcknowledgeEscalation() {
  const qc = useQueryClient();
  return useMutation<EscalationAcknowledgeResponse, Error, string>({
    mutationFn: (escalationId) =>
      api.post<EscalationAcknowledgeResponse>(`/nurse/escalations/${escalationId}/acknowledge`, {}),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: NURSE_KEYS.queue });
    },
  });
}

export function useRecordVitals() {
  const qc = useQueryClient();
  return useMutation<
    NurseVitalsCreateResponse,
    Error,
    { patientId: string; payload: NurseVitalsCreateRequest }
  >({
    mutationFn: ({ patientId, payload }) =>
      api.post<NurseVitalsCreateResponse>(`/nurse/patients/${patientId}/vitals`, payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: NURSE_KEYS.queue });
    },
  });
}

export function useRecordLabs() {
  const qc = useQueryClient();
  return useMutation<
    Record<string, unknown>,
    Error,
    { patientId: string; payload: NurseLabsCreateRequest }
  >({
    mutationFn: ({ patientId, payload }) =>
      api.post<Record<string, unknown>>(`/nurse/patients/${patientId}/labs`, payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: NURSE_KEYS.queue });
      qc.invalidateQueries({ queryKey: NURSE_KEYS.orders });
    },
  });
}

export function useUploadPatientXray() {
  const qc = useQueryClient();
  return useMutation<
    Record<string, unknown>,
    Error,
    { patientId: string; file: File }
  >({
    mutationFn: ({ patientId, file }) => {
      const formData = new FormData();
      formData.append("file", file);
      return api.post<Record<string, unknown>>(`/nurse/patients/${patientId}/xray`, formData);
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: NURSE_KEYS.queue });
      qc.invalidateQueries({ queryKey: NURSE_KEYS.orders });
    },
  });
}

export function useCompileNurseSbar() {
  return useMutation<NurseSbarResponse, Error, string>({
    mutationFn: (patientId) =>
      api.post<NurseSbarResponse>(`/nurse/patients/${patientId}/sbar-compiler`, {}),
  });
}

export function useStartNurseOrder() {
  const qc = useQueryClient();
  return useMutation<NurseOrderItem, Error, string>({
    mutationFn: (orderId) =>
      api.post<NurseOrderItem>(`/nurse/orders/${orderId}/start`, {}),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: NURSE_KEYS.orders });
    },
  });
}

export function useFulfillNurseOrder() {
  const qc = useQueryClient();
  return useMutation<
    NurseOrderItem,
    Error,
    { orderId: string; completionNotes: string }
  >({
    mutationFn: ({ orderId, completionNotes }) =>
      api.post<NurseOrderItem>(`/nurse/orders/${orderId}/fulfill`, {
        completion_notes: completionNotes,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: NURSE_KEYS.orders });
    },
  });
}
