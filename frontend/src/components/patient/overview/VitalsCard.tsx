"use client";

import React from "react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { RiskBandBadge } from "@/components/clinical/RiskBandBadge";
import { Activity, Heart, Wind, Thermometer, Gauge, Clock } from "lucide-react";
import type { VitalsRecord } from "@/types/patient";

interface VitalsCardProps {
  vitals: VitalsRecord | null;
}

export function VitalsCard({ vitals }: VitalsCardProps) {
  if (!vitals) {
    return (
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="text-base font-semibold flex items-center gap-2">
              <Activity className="h-4 w-4 text-sky-600" />
              Latest Clinical Vitals & Acuity
            </CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-slate-500 italic">No vitals recorded yet. Observations will appear after clinical triage intake.</p>
        </CardContent>
      </Card>
    );
  }

  const news2 = vitals.news2;
  const recordedFormatted = vitals.recorded_at
    ? new Date(vitals.recorded_at).toLocaleString("en-IN", {
        dateStyle: "medium",
        timeStyle: "short",
      })
    : "Recent";

  return (
    <Card className="border-slate-200 shadow-sm">
      <CardHeader className="pb-3 border-b border-slate-100">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <CardTitle className="text-base font-semibold flex items-center gap-2 text-slate-900">
              <Activity className="h-5 w-5 text-sky-600" />
              Latest Clinical Vitals
            </CardTitle>
            <p className="text-xs text-slate-500 flex items-center gap-1 mt-0.5">
              <Clock className="h-3.5 w-3.5" />
              Recorded: {recordedFormatted}
            </p>
          </div>
          {news2 && (
            <div className="flex items-center gap-2">
              <RiskBandBadge
                band={news2.risk_band}
                score={news2.total_score}
                showScore={true}
              />
            </div>
          )}
        </div>
      </CardHeader>

      <CardContent className="pt-4">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {/* SpO2 */}
          <div className="rounded-lg bg-sky-50/70 border border-sky-100 p-2.5">
            <div className="flex items-center justify-between text-xs text-sky-800 font-medium">
              <span>Oxygen (SpO2)</span>
              <Wind className="h-3.5 w-3.5 text-sky-600" />
            </div>
            <div className="mt-1 text-xl font-bold text-sky-950">
              {vitals.oxygen_saturation}%
            </div>
            <div className="text-[11px] text-sky-700 mt-0.5">
              {vitals.is_on_supplemental_o2 ? "On Supplemental O2" : "Room Air (Scale 1)"}
            </div>
          </div>

          {/* Blood Pressure */}
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-2.5">
            <div className="flex items-center justify-between text-xs text-slate-700 font-medium">
              <span>Blood Pressure</span>
              <Gauge className="h-3.5 w-3.5 text-slate-500" />
            </div>
            <div className="mt-1 text-xl font-bold text-slate-900">
              {vitals.systolic_bp}
              {vitals.diastolic_bp ? `/${vitals.diastolic_bp}` : ""}
              <span className="text-xs font-normal text-slate-500 ml-1">mmHg</span>
            </div>
            <div className="text-[11px] text-slate-500 mt-0.5">
              Systolic: {vitals.systolic_bp} mmHg
            </div>
          </div>

          {/* Heart Rate */}
          <div className="rounded-lg bg-rose-50/70 border border-rose-100 p-2.5">
            <div className="flex items-center justify-between text-xs text-rose-800 font-medium">
              <span>Heart Rate</span>
              <Heart className="h-3.5 w-3.5 text-rose-600" />
            </div>
            <div className="mt-1 text-xl font-bold text-rose-950">
              {vitals.heart_rate}
              <span className="text-xs font-normal text-rose-700 ml-1">bpm</span>
            </div>
            <div className="text-[11px] text-rose-700 mt-0.5">Pulse Rate</div>
          </div>

          {/* Temperature */}
          <div className="rounded-lg bg-amber-50/70 border border-amber-100 p-2.5">
            <div className="flex items-center justify-between text-xs text-amber-800 font-medium">
              <span>Temperature</span>
              <Thermometer className="h-3.5 w-3.5 text-amber-600" />
            </div>
            <div className="mt-1 text-xl font-bold text-amber-950">
              {vitals.temperature}
              <span className="text-xs font-normal text-amber-700 ml-1">°C</span>
            </div>
            <div className="text-[11px] text-amber-700 mt-0.5">
              Resp: {vitals.respiratory_rate} /min
            </div>
          </div>
        </div>

        {/* Clinical Monitoring Action */}
        {news2?.clinical_action && (
          <div className="mt-3 rounded-md bg-slate-100/80 px-3 py-2 text-xs text-slate-700 border border-slate-200 flex items-start gap-2">
            <span className="font-semibold text-slate-900 whitespace-nowrap">Clinical Action:</span>
            <span>{news2.clinical_action}</span>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
