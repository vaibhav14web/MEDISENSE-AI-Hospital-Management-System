"use client";

import React from "react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { FlaskConical, AlertTriangle, CheckCircle2 } from "lucide-react";
import type { LabResultItem } from "@/types/patient";

interface LabResultsCardProps {
  labResults: LabResultItem[];
}

export function LabResultsCard({ labResults }: LabResultsCardProps) {
  return (
    <Card className="border-slate-200 shadow-sm">
      <CardHeader className="pb-3 border-b border-slate-100">
        <div className="flex items-center justify-between">
          <CardTitle className="text-base font-semibold flex items-center gap-2 text-slate-900">
            <FlaskConical className="h-5 w-5 text-indigo-600" />
            Recent Diagnostic Lab Results ({labResults.length})
          </CardTitle>
          <span className="text-xs text-slate-500">Verified Lab Reports</span>
        </div>
      </CardHeader>
      <CardContent className="pt-4 p-0 sm:p-6 sm:pt-4">
        {labResults.length === 0 ? (
          <p className="p-4 sm:p-0 text-sm text-slate-500 italic">No recent pathology or biochemical lab results available.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-slate-600">
              <thead className="bg-slate-50 text-xs uppercase font-semibold text-slate-700 border-b border-slate-200">
                <tr>
                  <th scope="col" className="px-4 py-2.5">Test Name</th>
                  <th scope="col" className="px-4 py-2.5">Result</th>
                  <th scope="col" className="px-4 py-2.5">Reference Range</th>
                  <th scope="col" className="px-4 py-2.5">Performed</th>
                  <th scope="col" className="px-4 py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {labResults.map((lab) => (
                  <tr key={lab.id} className="hover:bg-slate-50/60 transition-colors">
                    <td className="px-4 py-3 font-medium text-slate-900">
                      <div>{lab.test_name}</div>
                      <div className="text-xs text-slate-400 font-mono">{lab.test_code}</div>
                    </td>
                    <td className="px-4 py-3">
                      <span className="font-bold text-slate-900 text-sm">{lab.result_value}</span>
                      {lab.unit && <span className="ml-1 text-xs text-slate-500">{lab.unit}</span>}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500">
                      {lab.reference_range || "Standard"}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500">
                      {lab.performed_at
                        ? new Date(lab.performed_at).toLocaleDateString("en-IN")
                        : "Recent"}
                    </td>
                    <td className="px-4 py-3">
                      {lab.abnormal_flag ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2 py-0.5 text-xs font-semibold text-rose-800">
                          <AlertTriangle className="h-3.5 w-3.5 text-rose-600" />
                          ABNORMAL
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-medium text-emerald-700">
                          <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                          NORMAL
                        </span>
                      )}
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
