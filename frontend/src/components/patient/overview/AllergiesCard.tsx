"use client";

import React from "react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { AlertCircle, ShieldAlert } from "lucide-react";
import { cn } from "@/lib/utils";
import type { ActiveAllergyItem } from "@/types/patient";

interface AllergiesCardProps {
  allergies: ActiveAllergyItem[];
}

export function AllergiesCard({ allergies }: AllergiesCardProps) {
  const getSeverityStyle = (severity: string) => {
    switch (severity.toLowerCase()) {
      case "severe":
      case "life_threatening":
        return "bg-rose-100 text-rose-900 border-rose-300 font-bold";
      case "moderate":
        return "bg-amber-100 text-amber-900 border-amber-300 font-medium";
      default:
        return "bg-slate-100 text-slate-800 border-slate-200 font-medium";
    }
  };

  return (
    <Card className="border-slate-200 shadow-sm">
      <CardHeader className="pb-3 border-b border-slate-100">
        <div className="flex items-center justify-between">
          <CardTitle className="text-base font-semibold flex items-center gap-2 text-slate-900">
            <ShieldAlert className="h-5 w-5 text-rose-600" />
            Active Clinical Allergies ({allergies.length})
          </CardTitle>
          <span className="text-xs text-slate-500 font-mono">Stage 2 Safety Guard</span>
        </div>
      </CardHeader>
      <CardContent className="pt-4">
        {allergies.length === 0 ? (
          <p className="text-sm text-slate-500 italic">No drug or substance allergies currently recorded.</p>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {allergies.map((allergy) => (
              <div
                key={allergy.id}
                className="flex items-start justify-between p-3 rounded-lg border border-slate-200 bg-white"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-slate-900 text-sm">{allergy.allergen}</span>
                    <span
                      className={cn(
                        "inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] uppercase tracking-wide",
                        getSeverityStyle(allergy.severity)
                      )}
                    >
                      {allergy.severity}
                    </span>
                  </div>
                  <div className="text-xs text-slate-500 mt-1">
                    {allergy.allergen_type} {allergy.drug_class ? `• ${allergy.drug_class}` : ""}
                  </div>
                  {allergy.reaction && (
                    <div className="text-xs text-rose-700 mt-1 flex items-center gap-1 font-medium">
                      <AlertCircle className="h-3 w-3 shrink-0" />
                      <span>Reaction: {allergy.reaction}</span>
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
