"use client";

import React from "react";
import { AlertTriangle, PhoneCall, Building2 } from "lucide-react";

interface EmergencyCircuitBreakerProps {
  isActive?: boolean;
  isEmergencyActive?: boolean;
  escalationId?: string;
  reason?: string;
  onCallAmbulance?: () => void;
  className?: string;
}

const SYMPTOM_CODE_LABELS: Record<string, string> = {
  chest_pain: "chest pain",
  breathlessness: "shortness of breath",
  dyspnea: "difficulty breathing",
  cardiorespiratory_emergency: "urgent heart or breathing symptoms",
  altered_sensorium: "confusion or altered alertness",
  unconscious: "loss of consciousness",
  hematemesis: "vomiting blood",
  severe_bleeding: "severe bleeding",
  stroke_symptoms: "possible stroke warning signs",
  anaphylaxis: "severe allergic reaction",
};

/**
 * Abstracts internal backend rule tokens (e.g. `RED_FLAG_SYMPTOM:chest_pain; ...`)
 * into plain, empathetic patient-facing language without exposing internal codes.
 */
export function formatPatientEmergencyReason(raw?: string): string {
  const defaultMsg =
    "Urgent warning symptoms have been flagged on your record. For your safety, routine outpatient appointment booking is temporarily paused until you are evaluated by our emergency team.";

  if (!raw || !raw.trim()) return defaultMsg;

  const hasInternalToken =
    /RED_FLAG_SYMPTOM:|LLM3_IDENTIFIED_EMERGENCY|NEWS2_|EMERGENCY_CIRCUIT_BREAKER/i.test(raw);
  if (!hasInternalToken) return raw;

  const matches = Array.from(raw.matchAll(/RED_FLAG_SYMPTOM:([a-z0-9_]+)/gi)).map((m) => {
    const key = m[1].toLowerCase();
    return SYMPTOM_CODE_LABELS[key] || key.replace(/_/g, " ");
  });
  const uniqueSymptoms = Array.from(new Set(matches));

  if (uniqueSymptoms.length > 0) {
    return `Urgent symptoms reported (${uniqueSymptoms.join(", ")}) require immediate emergency evaluation. Routine outpatient booking is temporarily paused for your safety.`;
  }

  return defaultMsg;
}

export function EmergencyCircuitBreaker({
  isActive,
  isEmergencyActive,
  escalationId,
  reason,
  onCallAmbulance,
  className = "",
}: EmergencyCircuitBreakerProps) {
  const active = isEmergencyActive ?? isActive ?? false;
  if (!active) return null;

  const displayReason = formatPatientEmergencyReason(reason);

  return (
    <div
      role="alert"
      aria-live="assertive"
      className={`rounded-xl border-2 border-rose-500 bg-rose-50 p-6 text-rose-950 shadow-md ${className}`}
    >
      <div className="flex items-start space-x-4">
        <div className="flex h-12 w-12 flex-shrink-0 items-center justify-center rounded-full bg-rose-600 text-white animate-pulse">
          <AlertTriangle className="h-7 w-7" />
        </div>
        <div className="flex-1">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-xl font-bold tracking-tight text-rose-900">
              Urgent Medical Alert — Immediate Care Required
            </h2>
            {escalationId && (
              <span className="rounded bg-rose-200 px-2 py-0.5 font-mono text-xs font-semibold text-rose-800">
                Case Ref #{escalationId.slice(0, 8)}
              </span>
            )}
          </div>
          <p className="mt-2 text-sm font-medium text-rose-800 leading-relaxed">
            {displayReason}
          </p>
          <div className="mt-4 rounded-lg bg-white/80 p-4 border border-rose-200">
            <p className="text-sm font-semibold text-rose-900">
              Immediate Patient Action Required:
            </p>
            <ul className="mt-2 space-y-1 text-sm text-rose-800 list-disc list-inside">
              <li>Proceed immediately to the nearest Emergency Casualty Department.</li>
              <li>Do not wait for a scheduled OPD consultation.</li>
              <li>Notify accompanying family members or emergency contacts.</li>
            </ul>
          </div>

          <div className="mt-5 flex flex-wrap gap-3">
            <a
              href="tel:108"
              onClick={onCallAmbulance}
              className="inline-flex items-center space-x-2 rounded-lg bg-rose-600 px-5 py-2.5 text-sm font-bold text-white shadow transition hover:bg-rose-700 focus:outline-none focus:ring-2 focus:ring-rose-500 focus:ring-offset-2"
            >
              <PhoneCall className="h-4 w-4" />
              <span>Call 108 (National Ambulance)</span>
            </a>
            <a
              href="tel:102"
              className="inline-flex items-center space-x-2 rounded-lg bg-rose-100 border border-rose-300 px-4 py-2.5 text-sm font-semibold text-rose-900 hover:bg-rose-200"
            >
              <PhoneCall className="h-4 w-4 text-rose-700" />
              <span>Call 102 (Free Transport)</span>
            </a>
            <div className="inline-flex items-center space-x-2 px-3 py-2 text-xs font-medium text-rose-700">
              <Building2 className="h-4 w-4" />
              <span>Hospital ER: Ground Floor, Casualty Wing</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
