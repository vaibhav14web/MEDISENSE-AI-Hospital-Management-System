"use client";

import React from "react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { StatusBadge } from "@/components/clinical/StatusBadge";
import { Pill, ShieldCheck } from "lucide-react";
import type { ActivePrescriptionItem } from "@/types/patient";

interface PrescriptionsCardProps {
  prescriptions: ActivePrescriptionItem[];
}

export function PrescriptionsCard({ prescriptions }: PrescriptionsCardProps) {
  return (
    <Card className="border-slate-200 shadow-sm">
      <CardHeader className="pb-3 border-b border-slate-100">
        <div className="flex items-center justify-between">
          <CardTitle className="text-base font-semibold flex items-center gap-2 text-slate-900">
            <Pill className="h-5 w-5 text-emerald-600" />
            Active Prescriptions ({prescriptions.length})
          </CardTitle>
          <StatusBadge variant="clinical-record" label="Safety Verified" />
        </div>
      </CardHeader>
      <CardContent className="pt-4 p-0 sm:p-6 sm:pt-4">
        {prescriptions.length === 0 ? (
          <p className="p-4 sm:p-0 text-sm text-slate-500 italic">No active prescriptions currently on file.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-slate-600">
              <thead className="bg-slate-50 text-xs uppercase font-semibold text-slate-700 border-b border-slate-200">
                <tr>
                  <th scope="col" className="px-4 py-2.5">Medication</th>
                  <th scope="col" className="px-4 py-2.5">Drug Class</th>
                  <th scope="col" className="px-4 py-2.5">Regimen</th>
                  <th scope="col" className="px-4 py-2.5">Instructions</th>
                  <th scope="col" className="px-4 py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {prescriptions.map((rx) => (
                  <tr key={rx.id} className="hover:bg-slate-50/60 transition-colors">
                    <td className="px-4 py-3 font-medium text-slate-900">
                      <div>{rx.medication_name}</div>
                      <div className="text-xs text-slate-500 font-normal">{rx.generic_name}</div>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600">
                      <span className="inline-block rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-700">
                        {rx.drug_class}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs">
                      <span className="font-semibold text-slate-900">{rx.dosage}</span> • {rx.frequency}
                      <div className="text-slate-500 text-[11px]">{rx.route} ({rx.duration})</div>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600 max-w-[200px] truncate" title={rx.instructions}>
                      {rx.instructions || "As directed"}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge
                        variant={rx.status === "active" ? "confirmed" : "pending"}
                        label={rx.status.toUpperCase()}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
