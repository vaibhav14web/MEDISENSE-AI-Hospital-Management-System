"use client";

import React, { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { RiskBandBadge } from "@/components/clinical/RiskBandBadge";
import { UnavailableServiceNotice } from "@/components/clinical/UnavailableServiceNotice";
import { ApiError } from "@/types/auth";
import { validateVitalsBounds, validateXrayUploadFile } from "@/lib/phase4-helpers";
import {
  useCompileNurseSbar,
  useRecordLabs,
  useRecordVitals,
  useUploadPatientXray,
} from "@/hooks/useNurse";
import type { NurseQueuePatient, NurseVitalsCreateRequest } from "@/types/nurse";
import { Activity, FileSpreadsheet, FlaskConical, Image as ImageIcon, CheckCircle2, AlertCircle } from "lucide-react";

interface NurseIntakeStudioProps {
  patients: NurseQueuePatient[];
  selectedPatientId: string;
  onSelectPatient: (id: string) => void;
}

const LAB_PRESETS = [
  { code: "PLT", name: "Platelet Count", unit: "/µL", ref: "150,000 - 450,000 /µL" },
  { code: "ALT", name: "Alanine Aminotransferase (ALT)", unit: "U/L", ref: "7 - 56 U/L" },
  { code: "AST", name: "Aspartate Aminotransferase (AST)", unit: "U/L", ref: "10 - 40 U/L" },
  { code: "TBIL", name: "Total Bilirubin", unit: "mg/dL", ref: "0.2 - 1.2 mg/dL" },
  { code: "CREAT", name: "Serum Creatinine", unit: "mg/dL", ref: "0.70 - 1.30 mg/dL" },
];

export function NurseIntakeStudio({
  patients,
  selectedPatientId,
  onSelectPatient,
}: NurseIntakeStudioProps) {
  const [subTab, setSubTab] = useState<"vitals" | "labs" | "xray" | "sbar">("vitals");

  // Vitals form state
  const [vitalsForm, setVitalsForm] = useState<NurseVitalsCreateRequest>({
    respiratory_rate: 16,
    oxygen_saturation: 98,
    spo2_scale: 1,
    is_on_supplemental_o2: false,
    systolic_bp: 120,
    diastolic_bp: 80,
    heart_rate: 76,
    consciousness_level: "A",
    temperature: 37.0,
    height_cm: null,
    weight_kg: null,
  });
  const [vitalsValidationErrors, setVitalsValidationErrors] = useState<string[]>([]);

  // Labs form state
  const [labCode, setLabCode] = useState("PLT");
  const [labValue, setLabValue] = useState("");
  const [labFeedback, setLabFeedback] = useState<string | null>(null);

  // X-Ray upload state
  const [xrayFile, setXrayFile] = useState<File | null>(null);
  const [xrayError, setXrayError] = useState<string | null>(null);
  const [xraySuccess, setXraySuccess] = useState<string | null>(null);

  const recordVitals = useRecordVitals();
  const recordLabs = useRecordLabs();
  const uploadXray = useUploadPatientXray();
  const compileSbar = useCompileNurseSbar();

  const activePatient = patients.find((p) => p.patient_id === selectedPatientId) || patients[0];
  const effectivePatientId = activePatient?.patient_id || "";

  const handleVitalsSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!effectivePatientId) return;
    const check = validateVitalsBounds(vitalsForm);
    if (!check.valid) {
      setVitalsValidationErrors(check.errors);
      return;
    }
    setVitalsValidationErrors([]);
    recordVitals.mutate({ patientId: effectivePatientId, payload: vitalsForm });
  };

  const handleLabSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!effectivePatientId) return;
    const numeric = Number(labValue);
    if (!Number.isFinite(numeric)) {
      setLabFeedback("Please enter a valid numeric lab value.");
      return;
    }
    const preset = LAB_PRESETS.find((p) => p.code === labCode);
    setLabFeedback(null);
    recordLabs.mutate(
      {
        patientId: effectivePatientId,
        payload: {
          labs: [
            {
              test_code: labCode,
              test_name: preset?.name || labCode,
              numeric_value: numeric,
              unit: preset?.unit || "",
              reference_range: preset?.ref || "",
            },
          ],
        },
      },
      {
        onSuccess: () => {
          setLabFeedback(`Recorded ${labCode} = ${numeric} ${preset?.unit || ""} successfully.`);
          setLabValue("");
        },
      }
    );
  };

  const handleXraySubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!effectivePatientId || !xrayFile) return;
    const check = validateXrayUploadFile(xrayFile.name, xrayFile.size);
    if (!check.valid) {
      setXrayError(check.reason || "Invalid Chest X-Ray file.");
      return;
    }
    setXrayError(null);
    setXraySuccess(null);
    uploadXray.mutate(
      { patientId: effectivePatientId, file: xrayFile },
      {
        onSuccess: () => {
          setXraySuccess(`Uploaded ${xrayFile.name} to patient imaging record.`);
          setXrayFile(null);
        },
      }
    );
  };

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader className="pb-3">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div>
              <CardTitle className="text-base">Clinical Intake & Shift Handover Studio</CardTitle>
              <CardDescription>
                Select an assigned patient to record RCP NEWS2 vitals, LOINC labs, Chest X-Ray imaging, or compile SBAR handover.
              </CardDescription>
            </div>
            <div className="min-w-[240px]">
              <label className="block text-xs font-medium text-slate-600 mb-1">Active Patient</label>
              <select
                value={effectivePatientId}
                onChange={(e) => onSelectPatient(e.target.value)}
                className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-teal-600 focus:outline-none"
              >
                {patients.length === 0 ? (
                  <option value="">No assigned patients in current shift</option>
                ) : (
                  patients.map((p) => (
                    <option key={p.patient_id} value={p.patient_id}>
                      {p.full_name} ({p.gender || "—"})
                    </option>
                  ))
                )}
              </select>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3 mb-5">
            <Button
              type="button"
              variant={subTab === "vitals" ? "primary" : "outline"}
              size="sm"
              onClick={() => setSubTab("vitals")}
            >
              <Activity className="h-4 w-4 mr-1.5" />
              7-Param NEWS2 Vitals
            </Button>
            <Button
              type="button"
              variant={subTab === "labs" ? "primary" : "outline"}
              size="sm"
              onClick={() => setSubTab("labs")}
            >
              <FlaskConical className="h-4 w-4 mr-1.5" />
              LOINC Lab Entry
            </Button>
            <Button
              type="button"
              variant={subTab === "xray" ? "primary" : "outline"}
              size="sm"
              onClick={() => setSubTab("xray")}
            >
              <ImageIcon className="h-4 w-4 mr-1.5" />
              Chest X-Ray Upload
            </Button>
            <Button
              type="button"
              variant={subTab === "sbar" ? "primary" : "outline"}
              size="sm"
              onClick={() => setSubTab("sbar")}
            >
              <FileSpreadsheet className="h-4 w-4 mr-1.5" />
              SBAR Handover Compiler
            </Button>
          </div>

          {!effectivePatientId ? (
            <p className="text-sm text-slate-500">
              No patients are currently assigned to your active shift. Clinical intake controls are disabled.
            </p>
          ) : subTab === "vitals" ? (
            <form onSubmit={handleVitalsSubmit} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Resp. Rate (/min)</label>
                  <Input
                    type="number"
                    value={vitalsForm.respiratory_rate}
                    onChange={(e) => setVitalsForm({ ...vitalsForm, respiratory_rate: Number(e.target.value) })}
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">SpO2 (%)</label>
                  <Input
                    type="number"
                    step="0.5"
                    value={vitalsForm.oxygen_saturation}
                    onChange={(e) => setVitalsForm({ ...vitalsForm, oxygen_saturation: Number(e.target.value) })}
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">SpO2 Scale</label>
                  <select
                    value={vitalsForm.spo2_scale}
                    onChange={(e) => setVitalsForm({ ...vitalsForm, spo2_scale: Number(e.target.value) as 1 | 2 })}
                    className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value={1}>Scale 1 (Standard)</option>
                    <option value={2}>Scale 2 (Hypercapnic 88-92%)</option>
                  </select>
                </div>
                <div className="flex items-end pb-2">
                  <label className="inline-flex items-center space-x-2 text-sm text-slate-700 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={vitalsForm.is_on_supplemental_o2}
                      onChange={(e) => setVitalsForm({ ...vitalsForm, is_on_supplemental_o2: e.target.checked })}
                      className="rounded border-slate-300"
                    />
                    <span>Supplemental O2</span>
                  </label>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Systolic BP (mmHg)</label>
                  <Input
                    type="number"
                    value={vitalsForm.systolic_bp}
                    onChange={(e) => setVitalsForm({ ...vitalsForm, systolic_bp: Number(e.target.value) })}
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Diastolic BP (mmHg)</label>
                  <Input
                    type="number"
                    value={vitalsForm.diastolic_bp ?? ""}
                    onChange={(e) =>
                      setVitalsForm({
                        ...vitalsForm,
                        diastolic_bp: e.target.value ? Number(e.target.value) : null,
                      })
                    }
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Heart Rate (bpm)</label>
                  <Input
                    type="number"
                    value={vitalsForm.heart_rate}
                    onChange={(e) => setVitalsForm({ ...vitalsForm, heart_rate: Number(e.target.value) })}
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Temperature (°C)</label>
                  <Input
                    type="number"
                    step="0.1"
                    value={vitalsForm.temperature}
                    onChange={(e) => setVitalsForm({ ...vitalsForm, temperature: Number(e.target.value) })}
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Consciousness (ACVPU)</label>
                  <select
                    value={vitalsForm.consciousness_level}
                    onChange={(e) =>
                      setVitalsForm({
                        ...vitalsForm,
                        consciousness_level: e.target.value as NurseVitalsCreateRequest["consciousness_level"],
                      })
                    }
                    className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="A">A — Alert</option>
                    <option value="C">C — New Confusion</option>
                    <option value="V">V — Voice</option>
                    <option value="P">P — Pain</option>
                    <option value="U">U — Unresponsive</option>
                  </select>
                </div>
              </div>

              {vitalsValidationErrors.length > 0 && (
                <div className="rounded-md border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800 space-y-1">
                  {vitalsValidationErrors.map((err, i) => (
                    <div key={i} className="flex items-center gap-1.5">
                      <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                      <span>{err}</span>
                    </div>
                  ))}
                </div>
              )}

              <Button type="submit" disabled={recordVitals.isPending}>
                {recordVitals.isPending ? "Recording & Scoring NEWS2..." : "Record Vitals & Compute NEWS2"}
              </Button>

              {recordVitals.data && (
                <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2 text-sm font-semibold text-emerald-900">
                      <CheckCircle2 className="h-4 w-4 text-emerald-700" />
                      <span>Vitals Recorded — Deterministic RCP NEWS2 Computed</span>
                    </div>
                    <RiskBandBadge
                      band={recordVitals.data.risk_band === "HIGH" ? "EMERGENCY" : recordVitals.data.risk_band}
                      score={recordVitals.data.total_score}
                    />
                  </div>
                  <p className="text-xs text-slate-700">{recordVitals.data.clinical_action}</p>
                  {recordVitals.data.auto_escalate && (
                    <p className="text-xs font-semibold text-rose-700">
                      Auto-escalation triggered (Escalation ID: {recordVitals.data.escalation_id || "Created"}).
                    </p>
                  )}
                </div>
              )}
              {recordVitals.isError && (
                <p className="text-xs text-rose-700">{recordVitals.error.message}</p>
              )}
            </form>
          ) : subTab === "labs" ? (
            <form onSubmit={handleLabSubmit} className="space-y-4 max-w-xl">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Biomarker (LOINC / Code)</label>
                  <select
                    value={labCode}
                    onChange={(e) => setLabCode(e.target.value)}
                    className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    {LAB_PRESETS.map((p) => (
                      <option key={p.code} value={p.code}>
                        {p.code} — {p.name} ({p.unit})
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Quantitative Value</label>
                  <Input
                    type="number"
                    step="any"
                    placeholder="e.g. 145000"
                    value={labValue}
                    onChange={(e) => setLabValue(e.target.value)}
                  />
                </div>
              </div>
              <Button type="submit" disabled={recordLabs.isPending}>
                {recordLabs.isPending ? "Saving Lab Result..." : "Record Lab Biomarker"}
              </Button>
              {labFeedback && <p className="text-xs text-emerald-700 font-medium">{labFeedback}</p>}
              {recordLabs.isError && <p className="text-xs text-rose-700">{recordLabs.error.message}</p>}
            </form>
          ) : subTab === "xray" ? (
            <form onSubmit={handleXraySubmit} className="space-y-4 max-w-xl">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  2D Chest Radiograph (PNG / JPEG, max 20 MB)
                </label>
                <input
                  type="file"
                  accept=".png,.jpg,.jpeg,image/png,image/jpeg"
                  onChange={(e) => {
                    setXrayFile(e.target.files?.[0] || null);
                    setXrayError(null);
                    setXraySuccess(null);
                  }}
                  className="block w-full text-sm text-slate-700 file:mr-3 file:rounded-md file:border file:border-slate-300 file:bg-slate-50 file:px-3 file:py-1.5 file:text-xs file:font-medium hover:file:bg-slate-100"
                />
              </div>
              <Button type="submit" disabled={!xrayFile || uploadXray.isPending}>
                {uploadXray.isPending ? "Uploading Chest X-Ray..." : "Upload Chest X-Ray"}
              </Button>
              {xrayError && <p className="text-xs text-rose-700">{xrayError}</p>}
              {xraySuccess && <p className="text-xs text-emerald-700 font-medium">{xraySuccess}</p>}
              {uploadXray.isError && (
                uploadXray.error instanceof ApiError && uploadXray.error.status === 503 ? (
                  <UnavailableServiceNotice
                    serviceName="Chest X-Ray Analysis Service (DL-1)"
                    errorDetail={uploadXray.error.message}
                  />
                ) : (
                  <p className="text-xs text-rose-700">{uploadXray.error.message}</p>
                )
              )}
            </form>
          ) : (
            <div className="space-y-4">
              <p className="text-xs text-slate-600">
                Synthesizes a deterministic SBAR shift handover grounded in the patient&apos;s latest RCP NEWS2 vitals, labs, and allergy record.
              </p>
              <Button
                type="button"
                disabled={compileSbar.isPending}
                onClick={() => compileSbar.mutate(effectivePatientId)}
              >
                {compileSbar.isPending ? "Compiling SBAR Handover..." : "Compile SBAR Handover"}
              </Button>

              {compileSbar.isError && (
                compileSbar.error instanceof ApiError && compileSbar.error.status === 503 ? (
                  <UnavailableServiceNotice
                    serviceName="Nurse SBAR Handover Compiler"
                    errorDetail={compileSbar.error.message}
                  />
                ) : (
                  <div className="rounded-md border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">
                    {compileSbar.error.message}
                  </div>
                )
              )}

              {compileSbar.data && (
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-3 text-sm">
                  <div className="flex items-center justify-between border-b border-slate-200 pb-2">
                    <span className="font-semibold text-slate-900">Shift Handover Summary (SBAR)</span>
                    {compileSbar.data.provenance && (
                      <span className="font-mono text-xs text-slate-600">
                        NEWS2 Score: {compileSbar.data.provenance.news2_score} ({compileSbar.data.provenance.news2_risk_band})
                      </span>
                    )}
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {Object.entries(compileSbar.data)
                      .filter(([k]) => k !== "provenance")
                      .map(([key, val]) => (
                        <div key={key} className="rounded-md border border-slate-200 bg-white p-3">
                          <p className="text-[11px] font-semibold uppercase tracking-wider text-teal-700 mb-1">
                            {key.replace(/_/g, " ")}
                          </p>
                          {Array.isArray(val) ? (
                            <ul className="list-disc list-inside space-y-1 text-xs text-slate-700">
                              {val.map((item, idx) => (
                                <li key={idx}>
                                  {typeof item === "string"
                                    ? item
                                    : typeof item === "object" && item !== null && "item" in item
                                    ? String((item as Record<string, unknown>).item)
                                    : JSON.stringify(item)}
                                </li>
                              ))}
                            </ul>
                          ) : typeof val === "object" && val !== null ? (
                            <div className="space-y-1 text-xs text-slate-700">
                              {Object.entries(val as Record<string, unknown>).map(([sk, sv]) => (
                                <div key={sk}>
                                  <span className="font-medium text-slate-900">{sk.replace(/_/g, " ")}:</span>{" "}
                                  <span>{String(sv)}</span>
                                </div>
                              ))}
                            </div>
                          ) : (
                            <p className="text-xs text-slate-700 leading-relaxed">{String(val)}</p>
                          )}
                        </div>
                      ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
