"use client";

import React from "react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { StatusBadge } from "@/components/clinical/StatusBadge";
import { Stethoscope, UserCheck, Calendar } from "lucide-react";
import type { VerifiedDiagnosisItem } from "@/types/patient";

interface DiagnosesCardProps {
  diagnoses: VerifiedDiagnosisItem[];
}

export function DiagnosesCard({ diagnoses }: DiagnosesCardProps) {
  return (
    <Card className="border-slate-200 shadow-sm">
      <CardHeader className="pb-3 border-b border-slate-100">
        <div className="flex items-center justify-between">
          <CardTitle className="text-base font-semibold flex items-center gap-2 text-slate-900">
            <Stethoscope className="h-5 w-5 text-sky-600" />
            Doctor-Verified Diagnoses ({diagnoses.length})
          </CardTitle>
          <StatusBadge variant="clinical-record" label="Physician Signed" />
        </div>
      </CardHeader>
      <CardContent className="pt-4">
        {diagnoses.length === 0 ? (
          <p className="text-sm text-slate-500 italic">No verified clinical diagnoses on record.</p>
        ) : (
          <div className="space-y-3">
            {diagnoses.map((diag) => (
              <div
                key={diag.id}
                className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-3 rounded-lg border border-slate-200 bg-slate-50/50 hover:bg-slate-50 transition-colors"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-slate-900 text-sm">{diag.diagnosis_name}</span>
                    <span className="inline-flex items-center rounded bg-sky-100 px-2 py-0.5 text-xs font-mono font-bold text-sky-800">
                      {diag.coding_system}: {diag.diagnosis_code}
                    </span>
                  </div>
                  {diag.description && (
                    <p className="text-xs text-slate-600 mt-1">{diag.description}</p>
                  )}
                </div>
                <div className="text-right text-xs text-slate-500 flex sm:flex-col items-center sm:items-end justify-between gap-1">
                  <div className="flex items-center gap-1 font-medium text-slate-700">
                    <UserCheck className="h-3.5 w-3.5 text-sky-600" />
                    <span>{diag.doctor_name || "Attending Physician"}</span>
                  </div>
                  {diag.diagnosed_at && (
                    <div className="flex items-center gap-1 text-[11px] text-slate-400">
                      <Calendar className="h-3 w-3" />
                      <span>{new Date(diag.diagnosed_at).toLocaleDateString("en-IN")}</span>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
