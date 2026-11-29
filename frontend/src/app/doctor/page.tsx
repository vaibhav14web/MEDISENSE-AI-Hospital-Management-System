"use client";

import React from "react";
import { RoleGuard } from "@/components/auth/RoleGuard";
import { useAuth } from "@/hooks/useAuth";
import { useDoctorPatients } from "@/hooks/useDoctor";
import { DoctorQueueTable } from "@/components/doctor/DoctorQueueTable";
import { UnavailableServiceNotice } from "@/components/clinical/UnavailableServiceNotice";
import { RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function DoctorDashboardPage() {
  const { user } = useAuth();
  const { data, isLoading, error, refetch, isError } = useDoctorPatients({ limit: 100, offset: 0 });

  const patients = data?.patients || [];

  return (
    <RoleGuard allowedRoles={["DOCTOR"]}>
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8 space-y-6">
        {/* Page Header */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-slate-200 pb-5">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              Doctor Workbench
            </h1>
            <p className="mt-1 text-sm text-slate-500">
              Dr. {user?.first_name} {user?.last_name || ""} — Patient queue, vitals acuity, and clinical tools.
            </p>
          </div>
          <div className="flex items-center space-x-3">
            <Button
              variant="outline"
              size="sm"
              onClick={() => refetch()}
              className="gap-1.5 text-xs text-slate-600 hover:text-slate-900"
              disabled={isLoading}
            >
              <RefreshCw className={`h-3.5 w-3.5 ${isLoading ? "animate-spin" : ""}`} />
              <span>Refresh Queue</span>
            </Button>
          </div>
        </div>

        {/* Fail-Closed HTTP 503 / Error Handling */}
        {isError && (
          <UnavailableServiceNotice
            serviceName="Doctor Clinical Roster Service"
            errorDetail={
              (error as any)?.message ||
              "Unable to load clinician patient roster from hospital database. Per clinical safety governance, no synthetic or speculative roster data is displayed."
            }
            onRetry={() => refetch()}
          />
        )}

        {/* Live Queue Table with Skeleton Loader */}
        {!isError && (
          <DoctorQueueTable patients={patients} isLoading={isLoading} />
        )}
      </div>
    </RoleGuard>
  );
}
