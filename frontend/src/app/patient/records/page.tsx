"use client";

import React from "react";
import { CloudConsentCard } from "@/components/patient/records/CloudConsentCard";
import { DocumentDropzone } from "@/components/patient/records/DocumentDropzone";
import { DocumentHistoryList } from "@/components/patient/records/DocumentHistoryList";
import { usePatientOverview } from "@/hooks/usePatient";
import { Loader2 } from "lucide-react";

export default function PatientRecordsPage() {
  const { data: overview, isLoading } = usePatientOverview();

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8 space-y-6">
      <div className="border-b border-slate-200 pb-4">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Medical Records &amp; Privacy
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Upload lab reports or prescriptions and manage your AI privacy preferences.
        </p>
      </div>

      <DocumentDropzone />

      {isLoading ? (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="h-6 w-6 animate-spin text-sky-600 mr-2" />
          <span className="text-sm text-slate-500">Loading documents...</span>
        </div>
      ) : (
        <DocumentHistoryList documents={overview?.uploaded_documents || []} />
      )}

      <CloudConsentCard />
    </div>
  );
}
