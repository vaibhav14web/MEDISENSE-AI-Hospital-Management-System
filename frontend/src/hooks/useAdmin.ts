"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api-client";
import type {
  AdminOverviewResponse,
  AdminReadinessResponse,
  AuditLogsResponse,
  FefoQueueResponse,
  OutbreakForecastRequest,
  OutbreakForecastResponse,
} from "@/types/admin";

export const ADMIN_KEYS = {
  overview: ["admin", "overview"] as const,
  fefo: (days: number) => ["admin", "fefo", days] as const,
  auditLogs: (limit: number, offset: number, category: string) =>
    ["admin", "audit-logs", limit, offset, category] as const,
};

export function useAdminOverview() {
  return useQuery<AdminOverviewResponse>({
    queryKey: ADMIN_KEYS.overview,
    queryFn: () => api.get<AdminOverviewResponse>("/admin/overview"),
    staleTime: 30_000,
  });
}

export function useFefoQueue(daysWarningThreshold = 90) {
  return useQuery<FefoQueueResponse>({
    queryKey: ADMIN_KEYS.fefo(daysWarningThreshold),
    queryFn: () =>
      api.get<FefoQueueResponse>(
        `/admin/pharmacy/fefo-queue?days_warning_threshold=${daysWarningThreshold}&limit=50&offset=0`
      ),
    staleTime: 30_000,
  });
}

export function useAuditLogs(limit = 25, offset = 0, actionCategory = "") {
  const qs = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });
  if (actionCategory.trim()) {
    qs.set("action_category", actionCategory.trim());
  }
  return useQuery<AuditLogsResponse>({
    queryKey: ADMIN_KEYS.auditLogs(limit, offset, actionCategory),
    queryFn: () => api.get<AuditLogsResponse>(`/admin/audit-logs?${qs.toString()}`),
    staleTime: 15_000,
  });
}

export function useOutbreakForecast() {
  return useMutation<OutbreakForecastResponse, Error, OutbreakForecastRequest>({
    mutationFn: (payload) =>
      api.post<OutbreakForecastResponse>("/admin/outbreak-forecast", payload),
  });
}

export function useAdminReadiness() {
  return useMutation<AdminReadinessResponse, Error, void>({
    mutationFn: () => api.post<AdminReadinessResponse>("/admin/readiness-compiler", {}),
  });
}
