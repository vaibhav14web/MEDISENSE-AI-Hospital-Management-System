"use client";

import React from "react";
import { useAuth } from "@/hooks/useAuth";
import { usePatientOverview } from "@/hooks/usePatient";
import { EmergencyCircuitBreaker } from "@/components/clinical/EmergencyCircuitBreaker";
import { UnavailableServiceNotice } from "@/components/clinical/UnavailableServiceNotice";
import { Button } from "@/components/ui/button";
import { VitalsCard } from "@/components/patient/overview/VitalsCard";
import { PrescriptionsCard } from "@/components/patient/overview/PrescriptionsCard";
import { DiagnosesCard } from "@/components/patient/overview/DiagnosesCard";
import { AllergiesCard } from "@/components/patient/overview/AllergiesCard";
import { LabResultsCard } from "@/components/patient/overview/LabResultsCard";
import { UpcomingAppointmentsCard } from "@/components/patient/overview/UpcomingAppointmentsCard";
import { Loader2, RefreshCw } from "lucide-react";

export default function PatientOverviewPage() {
  const { user } = useAuth();
  const { data: overview, isLoading, isError, error, refetch } = usePatientOverview();

  if (isLoading) {
    return (
      <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8 flex flex-col items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-sky-600 mb-3" />
        <p className="text-sm font-medium text-slate-600">Retrieving patient health record...</p>
      </div>
    );
  }

  if (isError) {
    return (
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <UnavailableServiceNotice
          serviceName="Patient Clinical Record Service"
          errorDetail={(error as any)?.message || "Failed to load clinical overview"}
          onRetry={() => refetch()}
        />
      </div>
    );
  }

  const profile = overview?.profile;
  const escalation = overview?.active_emergency_escalation;
  const isEmergencyActive =
    escalation != null &&
    escalation.urgency_level === "EMERGENCY" &&
    escalation.status === "unacknowledged";

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8 space-y-6">
      {/* 1. Active Emergency Escalation Alert Banner */}
      <EmergencyCircuitBreaker
        isActive={isEmergencyActive}
        escalationId={escalation?.id}
        reason={escalation?.triggered_by_rule}
      />

      {/* 2. Patient Header & Quick Demographics */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              {profile?.full_name || `${user?.first_name} ${user?.last_name || ""}`}
            </h1>
            <p className="text-xs sm:text-sm text-slate-500 mt-1">
              {profile?.gender || "Patient"}
              {profile?.blood_group && (
                <span className="font-semibold text-rose-700"> • Blood Group: {profile.blood_group}</span>
              )}
              {profile?.date_of_birth && <span> • DOB: {profile.date_of_birth}</span>}
            </p>
          </div>

          <Button
            size="sm"
            variant="outline"
            onClick={() => refetch()}
            title="Refresh Health Records"
            className="text-slate-600"
          >
            <RefreshCw className="h-4 w-4 mr-1.5" />
            Refresh
          </Button>
        </div>
      </div>

      {/* 3. Vitals & NEWS2 Card */}
      <VitalsCard vitals={overview?.latest_vitals || null} />

      {/* 4. Two-Column Clinical Grid: Appointments & Prescriptions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <UpcomingAppointmentsCard appointments={overview?.appointments || []} />
        <PrescriptionsCard prescriptions={overview?.active_prescriptions || []} />
      </div>

      {/* 5. Two-Column Clinical Grid: Diagnoses & Allergies */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <DiagnosesCard diagnoses={overview?.verified_diagnoses || []} />
        <AllergiesCard allergies={overview?.active_allergies || []} />
      </div>

      {/* 6. Diagnostic Lab Results */}
      <LabResultsCard labResults={overview?.lab_results || []} />
    </div>
  );
}
