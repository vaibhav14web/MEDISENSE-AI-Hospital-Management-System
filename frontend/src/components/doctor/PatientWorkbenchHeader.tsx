"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  User,
  Activity,
  Heart,
  Thermometer,
  Wind,
  Droplets,
  AlertOctagon,
  ShieldAlert,
  ShieldCheck,
  Lock,
  Unlock,
  CheckCircle2,
  XCircle,
} from "lucide-react";
import { RiskBandBadge } from "@/components/clinical/RiskBandBadge";
import { StatusBadge } from "@/components/clinical/StatusBadge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { validateBreakGlassJustification } from "@/lib/doctor-safety";
import type { DoctorPatientProfile, DoctorVitalsRecord } from "@/types/doctor";

interface PatientWorkbenchHeaderProps {
  profile: DoctorPatientProfile;
  vitals: DoctorVitalsRecord | null;
  isBreakGlass?: boolean;
  breakGlassReason?: string | null;
  isOutOfScope?: boolean;
  onSubmitBreakGlass?: (reason: string) => void;
}

export function PatientWorkbenchHeader({
  profile,
  vitals,
  isBreakGlass = false,
  breakGlassReason = null,
  isOutOfScope = false,
  onSubmitBreakGlass,
}: PatientWorkbenchHeaderProps) {
  const [showBreakGlassModal, setShowBreakGlassModal] = useState(isOutOfScope);
  const [justificationInput, setJustificationInput] = useState("");
  const [validationError, setValidationError] = useState<string | null>(null);

  const news2 = vitals?.news2;

  // Pre-approved clinical reason templates to accelerate emergency documentation
  const templates = [
    "Emergency casualty triage evaluation and acute stabilization",
    "Cross-cover critical patient escalation in ICU/HDU ward",
    "Urgent inpatient clinical consult requested by duty nurse",
  ];

  const handleApplyTemplate = (tpl: string) => {
    setJustificationInput(tpl);
    setValidationError(null);
  };

  const handleValidateAndSubmit = () => {
    const result = validateBreakGlassJustification(justificationInput);
    if (!result.isValid) {
      setValidationError(result.errorMessage || "Invalid clinical justification.");
      return;
    }

    setValidationError(null);
    if (onSubmitBreakGlass) {
      onSubmitBreakGlass(justificationInput);
    }
    setShowBreakGlassModal(false);
  };

  return (
    <div className="space-y-4">
      {/* 1. Break-Glass Active Notice Banner */}
      {isBreakGlass && (
        <div className="rounded-xl border border-amber-300 bg-amber-50 p-3.5 shadow-xs">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2 text-amber-900 text-sm font-semibold">
              <ShieldAlert className="h-4 w-4 text-amber-700 animate-pulse" />
              <span>Emergency Break-Glass Session Active — Access Audited to Immutable Log</span>
            </div>
            {breakGlassReason && (
              <span className="text-xs font-mono text-amber-800 bg-amber-100/70 px-2 py-0.5 rounded border border-amber-200">
                Reason: {breakGlassReason}
              </span>
            )}
          </div>
        </div>
      )}

      {/* 2. Top Banner: Demographics & Back Link */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex items-center space-x-4">
            <Link href="/doctor">
              <Button size="sm" variant="outline" className="h-9 gap-1.5 text-xs text-slate-600">
                <ArrowLeft className="h-3.5 w-3.5" />
                <span>Roster</span>
              </Button>
            </Link>

            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-sky-100 text-sky-800 font-bold text-base shadow-xs">
              {profile.full_name
                .split(" ")
                .map((n) => n[0])
                .join("")
                .slice(0, 2)
                .toUpperCase()}
            </div>

            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-xl font-bold tracking-tight text-slate-900">
                  {profile.full_name}
                </h1>
                <StatusBadge variant="clinical-record" label="Doctor Workbench" />
                {isBreakGlass ? (
                  <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 border border-amber-300 px-2 py-0.5 text-[11px] font-semibold text-amber-900">
                    <Unlock className="h-3 w-3 text-amber-700" />
                    Break-Glass
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-[11px] font-medium text-emerald-700">
                    <ShieldCheck className="h-3 w-3 text-emerald-600" />
                    Care Scope Assigned
                  </span>
                )}
              </div>
              <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-500">
                <span>
                  MRN: <strong className="font-mono text-slate-700">{profile.patient_id.slice(0, 8)}</strong>
                </span>
                <span>•</span>
                <span>
                  Age: <strong className="text-slate-700">{profile.age} years</strong>
                </span>
                <span>•</span>
                <span>
                  Gender: <strong className="text-slate-700">{profile.gender}</strong>
                </span>
                <span>•</span>
                <span>
                  Blood Group: <strong className="text-slate-800 font-semibold">{profile.blood_group}</strong>
                </span>
                {profile.phone && (
                  <>
                    <span>•</span>
                    <span>Tel: {profile.phone}</span>
                  </>
                )}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {news2 ? (
              <div className="flex flex-col items-end">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-semibold text-slate-500 uppercase">Acuity:</span>
                  <RiskBandBadge band={news2.risk_band} score={news2.total_score} />
                </div>
                {news2.clinical_action && (
                  <span className="text-[11px] text-slate-500 mt-1 max-w-xs text-right truncate">
                    {news2.clinical_action}
                  </span>
                )}
              </div>
            ) : (
              <span className="text-xs text-slate-400">Vitals not recorded</span>
            )}

            {!isBreakGlass && (
              <Button
                size="sm"
                variant="outline"
                onClick={() => setShowBreakGlassModal(true)}
                className="gap-1.5 text-xs text-slate-600 hover:text-amber-800 hover:border-amber-300"
              >
                <Lock className="h-3.5 w-3.5 text-slate-500" />
                <span>Break-Glass</span>
              </Button>
            )}
          </div>
        </div>

        {/* 3. Real-Time Vitals Metric Strip */}
        {vitals ? (
          <div className="mt-5 grid grid-cols-2 gap-3 border-t border-slate-100 pt-4 sm:grid-cols-3 md:grid-cols-6">
            <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-2.5">
              <div className="flex items-center justify-between text-slate-500 text-xs">
                <span>Heart Rate</span>
                <Heart className="h-3.5 w-3.5 text-rose-500" />
              </div>
              <div className="mt-1 flex items-baseline gap-1">
                <span className="text-lg font-bold text-slate-900">{vitals.heart_rate}</span>
                <span className="text-[10px] text-slate-400">bpm</span>
              </div>
            </div>

            <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-2.5">
              <div className="flex items-center justify-between text-slate-500 text-xs">
                <span>Blood Pressure</span>
                <Activity className="h-3.5 w-3.5 text-sky-500" />
              </div>
              <div className="mt-1 flex items-baseline gap-1">
                <span className="text-lg font-bold text-slate-900">
                  {vitals.systolic_bp}/{vitals.diastolic_bp ?? "--"}
                </span>
                <span className="text-[10px] text-slate-400">mmHg</span>
              </div>
            </div>

            <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-2.5">
              <div className="flex items-center justify-between text-slate-500 text-xs">
                <span>Resp Rate</span>
                <Wind className="h-3.5 w-3.5 text-teal-500" />
              </div>
              <div className="mt-1 flex items-baseline gap-1">
                <span className="text-lg font-bold text-slate-900">{vitals.respiratory_rate}</span>
                <span className="text-[10px] text-slate-400">/min</span>
              </div>
            </div>

            <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-2.5">
              <div className="flex items-center justify-between text-slate-500 text-xs">
                <span>SpO₂ Sat</span>
                <Droplets className="h-3.5 w-3.5 text-blue-500" />
              </div>
              <div className="mt-1 flex items-baseline gap-1">
                <span className="text-lg font-bold text-slate-900">{vitals.oxygen_saturation}%</span>
                {vitals.is_on_supplemental_o2 && (
                  <span className="text-[10px] font-semibold text-sky-600 bg-sky-100 px-1 rounded">
                    O₂
                  </span>
                )}
              </div>
            </div>

            <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-2.5">
              <div className="flex items-center justify-between text-slate-500 text-xs">
                <span>Temperature</span>
                <Thermometer className="h-3.5 w-3.5 text-amber-500" />
              </div>
              <div className="mt-1 flex items-baseline gap-1">
                <span className="text-lg font-bold text-slate-900">{vitals.temperature}°C</span>
                {vitals.temperature >= 38.5 && (
                  <span className="text-[10px] font-semibold text-rose-600 bg-rose-100 px-1 rounded">
                    Pyrexia
                  </span>
                )}
              </div>
            </div>

            <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-2.5">
              <div className="flex items-center justify-between text-slate-500 text-xs">
                <span>Consciousness</span>
                <AlertOctagon className="h-3.5 w-3.5 text-purple-500" />
              </div>
              <div className="mt-1 flex items-baseline gap-1">
                <span className="text-lg font-bold text-slate-900">
                  {vitals.consciousness_level === "A"
                    ? "Alert (A)"
                    : `ACVPU: ${vitals.consciousness_level}`}
                </span>
              </div>
            </div>
          </div>
        ) : null}
      </div>

      {/* 4. Break-Glass Modal */}
      {showBreakGlassModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-xs p-4">
          <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-6 shadow-xl animate-in fade-in zoom-in-95">
            <div className="flex items-center space-x-3 text-amber-700">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-100">
                <ShieldAlert className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-lg font-bold text-slate-900">
                  Clinical Break-Glass Justification
                </h3>
                <p className="text-xs text-slate-500">
                  Patient is outside assigned care scope. Clinical rationale required.
                </p>
              </div>
            </div>

            <div className="mt-4 space-y-3">
              <p className="text-xs text-slate-600">
                Per hospital governance policy, accessing records outside assigned care scope requires a clinical justification of at least <strong>15 characters</strong> and minimum <strong>2.5 bits/char Shannon entropy</strong>. This action is permanently audited in the immutable clinical security log.
              </p>

              <div>
                <label className="block text-xs font-semibold uppercase text-slate-700 mb-1">
                  Clinical Reason & Context
                </label>
                <textarea
                  rows={3}
                  value={justificationInput}
                  onChange={(e) => {
                    setJustificationInput(e.target.value);
                    if (validationError) setValidationError(null);
                  }}
                  placeholder="e.g., Emergency casualty triage evaluation and acute stabilization..."
                  className="w-full rounded-lg border border-slate-300 p-2.5 text-xs text-slate-800 focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
                />
              </div>

              {/* Real-time length & entropy feedback */}
              <div className="flex items-center justify-between text-[11px] text-slate-400">
                <span>
                  Length:{" "}
                  <strong
                    className={
                      justificationInput.trim().length >= 15 ? "text-emerald-600" : "text-slate-500"
                    }
                  >
                    {justificationInput.trim().length} / 15 chars
                  </strong>
                </span>
                <span>No repetitive tokens or generic boilerplate</span>
              </div>

              {validationError && (
                <div className="flex items-center space-x-1.5 rounded-lg bg-rose-50 border border-rose-200 p-2 text-xs text-rose-700">
                  <XCircle className="h-4 w-4 shrink-0" />
                  <span>{validationError}</span>
                </div>
              )}

              {/* Pre-approved templates */}
              <div className="space-y-1.5">
                <span className="text-[11px] font-semibold uppercase text-slate-500">
                  Quick Approved Templates:
                </span>
                <div className="flex flex-col gap-1.5">
                  {templates.map((tpl, i) => (
                    <button
                      key={i}
                      type="button"
                      onClick={() => handleApplyTemplate(tpl)}
                      className="text-left text-xs text-sky-700 hover:text-sky-900 bg-sky-50 hover:bg-sky-100/70 p-1.5 rounded border border-sky-100 transition-colors"
                    >
                      {tpl}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            <div className="mt-6 flex items-center justify-end space-x-3">
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  setShowBreakGlassModal(false);
                  setValidationError(null);
                }}
              >
                Cancel
              </Button>
              <Button
                variant="primary"
                size="sm"
                onClick={handleValidateAndSubmit}
                className="bg-amber-600 hover:bg-amber-700 text-white gap-1.5"
              >
                <Unlock className="h-3.5 w-3.5" />
                <span>Submit & Access Chart</span>
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
