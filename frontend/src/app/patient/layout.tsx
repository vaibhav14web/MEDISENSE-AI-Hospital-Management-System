"use client";

import React from "react";
import { RoleGuard } from "@/components/auth/RoleGuard";
import { PatientNav } from "@/components/patient/PatientNav";
import { usePatientOverview } from "@/hooks/usePatient";
import { isEmergencyBreakerTriggered } from "@/lib/patient-safety";

function PatientLayoutContent({ children }: { children: React.ReactNode }) {
  const { data: overview } = usePatientOverview();
  const hasActiveEmergency = isEmergencyBreakerTriggered(overview);

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      <PatientNav hasActiveEmergency={hasActiveEmergency} />
      <main className="flex-1 pb-12">
        {children}
      </main>
    </div>
  );
}

export default function PatientLayout({ children }: { children: React.ReactNode }) {
  return (
    <RoleGuard allowedRoles={["PATIENT"]}>
      <PatientLayoutContent>{children}</PatientLayoutContent>
    </RoleGuard>
  );
}
