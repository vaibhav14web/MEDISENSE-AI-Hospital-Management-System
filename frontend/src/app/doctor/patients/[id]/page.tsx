"use client";

import React, { use, useState } from "react";
import Link from "next/link";
import { RoleGuard } from "@/components/auth/RoleGuard";
import { useDoctorWorkbench } from "@/hooks/useDoctor";
import { PatientWorkbenchHeader } from "@/components/doctor/PatientWorkbenchHeader";
import { Ml1SymptomStudio } from "@/components/doctor/Ml1SymptomStudio";
import { VoiceRxStudio } from "@/components/doctor/VoiceRxStudio";
import { ChestXrayGradCamViewer } from "@/components/doctor/ChestXrayGradCamViewer";
import { MultiModalityImagingStudio } from "@/components/doctor/MultiModalityImagingStudio";
import { MultimodalFusionStudio } from "@/components/doctor/MultimodalFusionStudio";
import { SoapCompilerOrdersWorkbench } from "@/components/doctor/SoapCompilerOrdersWorkbench";
import { UnavailableServiceNotice } from "@/components/clinical/UnavailableServiceNotice";
import {
  Activity,
  Sparkles,
  Mic,
  Cpu,
  FileText,
  AlertTriangle,
  Heart,
  Droplets,
  Wind,
  Thermometer,
  ShieldAlert,
  Clock,
  ArrowLeft,
  Layers,
} from "lucide-react";
import { Button } from "@/components/ui/button";

interface PageProps {
  params: Promise<{ id: string }>;
}

export default function DoctorPatientWorkbenchPage({ params }: PageProps) {
  const resolvedParams = use(params);
  const patientId = resolvedParams.id;

  const [breakGlassReason, setBreakGlassReason] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<
    "overview" | "ml1" | "voicerx" | "cxr" | "soap" | "fusion"
  >("overview");

  const workbenchQuery = useDoctorWorkbench(patientId, breakGlassReason);
  const data = workbenchQuery.data;

  const isOutOfScope =
    (workbenchQuery.error as any)?.status === 403 ||
    (workbenchQuery.error as any)?.message?.toLowerCase().includes("scope");

  const is503FailClosed =
    workbenchQuery.isError &&
    ((workbenchQuery.error as any)?.status === 503 ||
      (workbenchQuery.error as any)?.message?.includes("503"));

  return (
    <RoleGuard allowedRoles={["DOCTOR"]}>
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8 space-y-6">
        {/* Loading State */}
        {workbenchQuery.isLoading && (
          <div className="space-y-6">
            <div className="h-44 rounded-2xl bg-slate-100 animate-pulse border border-slate-200" />
            <div className="h-12 w-96 rounded-xl bg-slate-100 animate-pulse" />
            <div className="h-96 rounded-2xl bg-slate-100 animate-pulse border border-slate-200" />
          </div>
        )}

        {/* Fail-Closed 503 Notice */}
        {is503FailClosed && (
          <div className="space-y-4">
            <Link href="/doctor">
              <Button variant="outline" size="sm" className="gap-1.5 text-xs">
                <ArrowLeft className="h-3.5 w-3.5" />
                <span>Back to Doctor Queue</span>
              </Button>
            </Link>
            <UnavailableServiceNotice
              serviceName="Doctor Patient Clinical Chart Service"
              errorDetail={
                (workbenchQuery.error as any)?.message ||
                "Patient clinical records are temporarily unavailable. Please retry shortly or contact hospital IT support."
              }
              onRetry={() => workbenchQuery.refetch()}
            />
          </div>
        )}

        {/* General Error (excluding 403 out-of-scope) */}
        {workbenchQuery.isError && !isOutOfScope && !is503FailClosed && (
          <div className="space-y-4">
            <Link href="/doctor">
              <Button variant="outline" size="sm" className="gap-1.5 text-xs">
                <ArrowLeft className="h-3.5 w-3.5" />
                <span>Back to Doctor Queue</span>
              </Button>
            </Link>
            <UnavailableServiceNotice
              serviceName="Patient Workbench Data Service"
              errorDetail={
                (workbenchQuery.error as any)?.message ||
                "Unable to retrieve clinical workbench record for this patient."
              }
              onRetry={() => workbenchQuery.refetch()}
            />
          </div>
        )}

        {/* Break-Glass Required Notice when 403 Forbidden Out of Care Scope */}
        {isOutOfScope && !data && (
          <div className="rounded-2xl border border-amber-300 bg-amber-50 p-6 space-y-4 text-amber-950">
            <div className="flex items-center space-x-3">
              <ShieldAlert className="h-7 w-7 text-amber-600 animate-pulse" />
              <div>
                <h3 className="text-lg font-bold">
                  Emergency Break-Glass Protocol Required
                </h3>
                <p className="text-xs text-amber-800">
                  This patient is outside your active assigned roster care scope (HTTP 403 Care Scope Enforced).
                </p>
              </div>
            </div>

            <PatientWorkbenchHeader
              profile={{
                patient_id: patientId,
                full_name: "Patient " + patientId.slice(0, 8),
                first_name: "Patient",
                last_name: null,
                age: 40,
                date_of_birth: null,
                gender: "Unspecified",
                blood_group: "Unknown",
                phone: null,
                address: null,
                email: "patient@medisense.hospital",
              }}
              vitals={null}
              isOutOfScope={true}
              onSubmitBreakGlass={(reason) => {
                setBreakGlassReason(reason);
              }}
            />
          </div>
        )}

        {/* Workbench Content when data loaded */}
        {data && (
          <div className="space-y-6">
            {/* Workbench Header with Break-Glass status & Demographics & Vitals */}
            <PatientWorkbenchHeader
              profile={data.patient_profile}
              vitals={data.latest_vitals}
              isBreakGlass={data.is_break_glass || Boolean(breakGlassReason)}
              breakGlassReason={data.break_glass_reason || breakGlassReason}
              isOutOfScope={!data.patient_profile}
              onSubmitBreakGlass={(reason) => {
                setBreakGlassReason(reason);
              }}
            />

            {/* Tabbed Clinical Navigation */}
            <div className="flex flex-wrap items-center gap-2 border-b border-slate-200 pb-2">
              <button
                type="button"
                onClick={() => setActiveTab("overview")}
                className={`flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition ${
                  activeTab === "overview"
                    ? "bg-sky-600 text-white shadow-xs"
                    : "bg-white text-slate-600 hover:bg-slate-100 border border-slate-200"
                }`}
              >
                <Activity className="h-4 w-4" />
                <span>1. Clinical Overview</span>
              </button>

              <button
                type="button"
                onClick={() => setActiveTab("ml1")}
                className={`flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition ${
                  activeTab === "ml1"
                    ? "bg-violet-600 text-white shadow-xs"
                    : "bg-white text-slate-600 hover:bg-slate-100 border border-slate-200"
                }`}
              >
                <Sparkles className="h-4 w-4" />
                <span>2. ML-1 AI Diagnostic Studio</span>
              </button>

              <button
                type="button"
                onClick={() => setActiveTab("voicerx")}
                className={`flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition ${
                  activeTab === "voicerx"
                    ? "bg-emerald-600 text-white shadow-xs"
                    : "bg-white text-slate-600 hover:bg-slate-100 border border-slate-200"
                }`}
              >
                <Mic className="h-4 w-4" />
                <span>3. Voice Rx &amp; Safety Gate</span>
              </button>

              <button
                type="button"
                onClick={() => setActiveTab("cxr")}
                className={`flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition ${
                  activeTab === "cxr"
                    ? "bg-sky-700 text-white shadow-xs"
                    : "bg-white text-slate-600 hover:bg-slate-100 border border-slate-200"
                }`}
              >
                <Cpu className="h-4 w-4" />
                <span>4. Multi-Modality Imaging</span>
              </button>

              <button
                type="button"
                onClick={() => setActiveTab("soap")}
                className={`flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition ${
                  activeTab === "soap"
                    ? "bg-indigo-600 text-white shadow-xs"
                    : "bg-white text-slate-600 hover:bg-slate-100 border border-slate-200"
                }`}
              >
                <FileText className="h-4 w-4" />
                <span>5. AI SOAP &amp; CPOE Orders</span>
              </button>

              <button
                type="button"
                onClick={() => setActiveTab("fusion")}
                className={`flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition ${
                  activeTab === "fusion"
                    ? "bg-purple-700 text-white shadow-xs"
                    : "bg-white text-slate-600 hover:bg-slate-100 border border-slate-200"
                }`}
              >
                <Layers className="h-4 w-4" />
                <span>6. 209-Disease &amp; Fusion</span>
              </button>
            </div>

            {/* TAB 1: Clinical Overview */}
            {activeTab === "overview" && (
              <div className="space-y-6">
                {/* 1. Allergies & Active Diagnoses */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  {/* Allergies Card */}
                  <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3">
                    <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                      <div className="flex items-center space-x-2">
                        <AlertTriangle className="h-4 w-4 text-rose-500" />
                        <h4 className="font-bold text-xs uppercase tracking-wider text-slate-700">
                          Documented Allergies ({data.allergies?.length || 0})
                        </h4>
                      </div>
                    </div>

                    {!data.allergies || data.allergies.length === 0 ? (
                      <p className="text-xs text-slate-400 italic py-2">No known allergies documented (NKDA).</p>
                    ) : (
                      <div className="space-y-2">
                        {data.allergies.map((allergy) => (
                          <div
                            key={allergy.id}
                            className="flex items-center justify-between rounded-lg border border-rose-100 bg-rose-50/50 p-2.5 text-xs"
                          >
                            <div>
                              <span className="font-bold text-slate-900">{allergy.allergen}</span>
                              {allergy.drug_class && (
                                <span className="text-slate-500 ml-1.5 font-mono text-[11px]">
                                  [{allergy.drug_class}]
                                </span>
                              )}
                              <p className="text-[11px] text-slate-500 mt-0.5">Reaction: {allergy.reaction || "Unspecified"}</p>
                            </div>
                            <span
                              className={`rounded px-1.5 py-0.2 text-[10px] font-bold uppercase ${
                                allergy.severity === "severe" || allergy.severity === "life_threatening"
                                  ? "bg-rose-200 text-rose-900"
                                  : "bg-amber-200 text-amber-900"
                              }`}
                            >
                              {allergy.severity}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Active Diagnoses Card */}
                  <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3">
                    <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                      <div className="flex items-center space-x-2">
                        <Activity className="h-4 w-4 text-sky-500" />
                        <h4 className="font-bold text-xs uppercase tracking-wider text-slate-700">
                          Active Diagnoses ({data.diagnoses?.length || 0})
                        </h4>
                      </div>
                    </div>

                    {!data.diagnoses || data.diagnoses.length === 0 ? (
                      <p className="text-xs text-slate-400 italic py-2">No active diagnoses recorded.</p>
                    ) : (
                      <div className="space-y-2">
                        {data.diagnoses.map((dx) => (
                          <div
                            key={dx.id}
                            className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 p-2.5 text-xs"
                          >
                            <div>
                              <span className="font-semibold text-slate-900">{dx.diagnosis_name}</span>
                              <span className="font-mono text-xs font-bold text-sky-700 bg-sky-50 px-1.5 py-0.2 rounded border border-sky-200 ml-2">
                                {dx.diagnosis_code}
                              </span>
                            </div>
                            <span className="rounded bg-slate-200 px-2 py-0.5 text-[10px] font-bold uppercase text-slate-700">
                              {dx.status}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>

                {/* 2. LOINC Lab Results with Abnormal Flags */}
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
                  <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                    <h4 className="font-bold text-xs uppercase tracking-wider text-slate-700">
                      Recent LOINC Laboratory Results ({data.lab_results?.length || 0})
                    </h4>
                  </div>

                  {!data.lab_results || data.lab_results.length === 0 ? (
                    <p className="text-xs text-slate-400 italic py-4">No recent laboratory panels on file.</p>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs text-slate-700">
                        <thead className="bg-slate-50 text-[11px] font-semibold text-slate-500 uppercase">
                          <tr>
                            <th className="py-2.5 px-3">Test Name &amp; Code</th>
                            <th className="py-2.5 px-3">Result</th>
                            <th className="py-2.5 px-3">Reference Range</th>
                            <th className="py-2.5 px-3">Status Flag</th>
                            <th className="py-2.5 px-3">Performed At</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {data.lab_results.map((lab) => (
                            <tr
                              key={lab.id}
                              className={`hover:bg-slate-50/50 ${
                                lab.abnormal_flag ? "bg-amber-50/40" : ""
                              }`}
                            >
                              <td className="py-2.5 px-3">
                                <span className="font-medium text-slate-900">{lab.test_name}</span>
                                <span className="font-mono text-[10px] text-slate-400 ml-1.5">
                                  [{lab.test_code}]
                                </span>
                              </td>
                              <td className="py-2.5 px-3 font-mono font-bold text-slate-900">
                                {lab.result_value} {lab.unit}
                              </td>
                              <td className="py-2.5 px-3 text-slate-500">{lab.reference_range}</td>
                              <td className="py-2.5 px-3">
                                {lab.abnormal_flag ? (
                                  <span className="rounded bg-rose-100 px-2 py-0.5 text-[10px] font-bold text-rose-800 uppercase">
                                    ABNORMAL
                                  </span>
                                ) : (
                                  <span className="rounded bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800 uppercase">
                                    NORMAL
                                  </span>
                                )}
                              </td>
                              <td className="py-2.5 px-3 text-slate-400 font-mono text-[11px]">
                                {lab.performed_at ? new Date(lab.performed_at).toLocaleDateString() : "—"}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>

                {/* 3. Active Prescriptions */}
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
                  <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                    <h4 className="font-bold text-xs uppercase tracking-wider text-slate-700">
                      Active Inpatient / Outpatient Prescriptions ({data.prescriptions?.length || 0})
                    </h4>
                  </div>

                  {!data.prescriptions || data.prescriptions.length === 0 ? (
                    <p className="text-xs text-slate-400 italic py-4">No active medications prescribed.</p>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs text-slate-700">
                        <thead className="bg-slate-50 text-[11px] font-semibold text-slate-500 uppercase">
                          <tr>
                            <th className="py-2.5 px-3">Medication</th>
                            <th className="py-2.5 px-3">Generic / Class</th>
                            <th className="py-2.5 px-3">Dosage</th>
                            <th className="py-2.5 px-3">Frequency</th>
                            <th className="py-2.5 px-3">Route</th>
                            <th className="py-2.5 px-3">Duration</th>
                            <th className="py-2.5 px-3">Status</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {data.prescriptions.map((rx) => (
                            <tr key={rx.id} className="hover:bg-slate-50/50">
                              <td className="py-2.5 px-3 font-semibold text-slate-900">
                                {rx.medication_name}
                              </td>
                              <td className="py-2.5 px-3 text-slate-500">
                                {rx.generic_name} ({rx.drug_class})
                              </td>
                              <td className="py-2.5 px-3 font-mono">{rx.dosage}</td>
                              <td className="py-2.5 px-3 font-mono uppercase">{rx.frequency}</td>
                              <td className="py-2.5 px-3 uppercase">{rx.route}</td>
                              <td className="py-2.5 px-3">{rx.duration}</td>
                              <td className="py-2.5 px-3">
                                <span className="rounded bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800 uppercase">
                                  {rx.status}
                                </span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* TAB 2: ML-1 AI Diagnostic Studio */}
            {activeTab === "ml1" && (
              <Ml1SymptomStudio
                patientId={patientId}
                initialSymptoms={data.symptoms}
                hepaticRisk={data.clean_hepatic_risk}
                pltVal={data.plt_val}
              />
            )}

            {/* TAB 3: Voice Prescription & Safety Gate */}
            {activeTab === "voicerx" && (
              <VoiceRxStudio
                patientId={patientId}
                activeDiagnoses={data.diagnoses}
                formularyMedications={data.formulary_medications}
              />
            )}

            {/* TAB 4: Multi-Modality Imaging (DL-2 Oncology/Radiology + DL-1 Chart CXR) */}
            {activeTab === "cxr" && (
              <div className="space-y-6">
                <MultiModalityImagingStudio />
                <ChestXrayGradCamViewer patientId={patientId} />
              </div>
            )}

            {/* TAB 5: AI SOAP & CPOE Orders */}
            {activeTab === "soap" && (
              <SoapCompilerOrdersWorkbench patientId={patientId} />
            )}

            {/* TAB 6: 209-Disease Differential & Multimodal Clinical Fusion */}
            {activeTab === "fusion" && (
              <MultimodalFusionStudio
                initialSymptoms={(data.symptoms || []).map((s) => s.symptom_name).filter(Boolean)}
                latestVitals={data.latest_vitals}
              />
            )}
          </div>
        )}
      </div>
    </RoleGuard>
  );
}
