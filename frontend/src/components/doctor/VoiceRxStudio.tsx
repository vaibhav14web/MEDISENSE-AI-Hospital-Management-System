"use client";

import React, { useState, useEffect, useRef, useMemo } from "react";
import {
  Mic,
  MicOff,
  Sparkles,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Plus,
  Trash2,
  RefreshCw,
  ArrowRight,
  FileText,
  Send,
  AlertOctagon,
  HelpCircle,
  Layers,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  useParsePrescription,
  usePreviewRxSafety,
  useIndicationAdvisory,
  useCommitPrescription,
  useTranscribeVoiceAudio,
} from "@/hooks/useDoctor";
import {
  canCommitPrescription,
  hasHardContraindications,
  hasSoftBlockingAlerts,
  isValidOverrideReason,
} from "@/lib/doctor-safety";
import type {
  DoctorDiagnosisItem,
  FormularyMedicationItem,
  RxDraftItem,
  RxSafetyValidationResult,
  IndicationAdvisoryResult,
  SafetyAlert,
  RecommendedAlternative,
} from "@/types/doctor";
import { UnavailableServiceNotice } from "@/components/clinical/UnavailableServiceNotice";

interface VoiceRxStudioProps {
  patientId: string;
  activeDiagnoses?: DoctorDiagnosisItem[];
  formularyMedications?: FormularyMedicationItem[];
}

export function VoiceRxStudio({
  patientId,
  activeDiagnoses = [],
  formularyMedications = [],
}: VoiceRxStudioProps) {
  // Voice transcript & dictation state
  const [transcript, setTranscript] = useState("");
  const [isListening, setIsListening] = useState(false);
  const [sttMode, setSttMode] = useState<"whisper" | "webspeech">("whisper");
  const [mediaRecorderSupported, setMediaRecorderSupported] = useState(false);
  const [speechSupported, setSpeechSupported] = useState(false);
  const [sttNotice, setSttNotice] = useState<string | null>(null);
  const [detectedLang, setDetectedLang] = useState<string | null>(null);
  const recognitionRef = useRef<any>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);

  // Draft prescription items
  const [draftItems, setDraftItems] = useState<RxDraftItem[]>([]);
  const [overrideReason, setOverrideReason] = useState("");
  const [commitSuccess, setCommitSuccess] = useState<string | null>(null);

  // Mutations
  const transcribeMutation = useTranscribeVoiceAudio();
  const parseMutation = useParsePrescription();
  const safetyPreviewMutation = usePreviewRxSafety();
  const indicationMutation = useIndicationAdvisory();
  const commitMutation = useCommitPrescription(patientId);

  // Extract diagnosis codes
  const candidateDiagnosisCodes = useMemo(
    () => activeDiagnoses.map((d) => d.diagnosis_code),
    [activeDiagnoses]
  );

  // Initialize MediaRecorder (Offline Server Whisper) & optional Web Speech API on mount
  useEffect(() => {
    if (typeof window !== "undefined") {
      if (typeof MediaRecorder !== "undefined" && typeof navigator.mediaDevices?.getUserMedia === "function") {
        setMediaRecorderSupported(true);
      }

      const SpeechRecognition =
        (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

      if (SpeechRecognition) {
        setSpeechSupported(true);
        const recognition = new SpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.lang = "en-IN"; // English (India) with Hinglish tolerance

        recognition.onresult = (event: any) => {
          let current = "";
          for (let i = 0; i < event.results.length; i++) {
            current += event.results[i][0].transcript + " ";
          }
          setTranscript(current.trim());
        };

        recognition.onerror = () => {
          setIsListening(false);
        };

        recognition.onend = () => {
          setIsListening(false);
        };

        recognitionRef.current = recognition;
      }
    }
  }, []);

  // Toggle voice dictation (Server-side Offline Whisper primary, Web Speech optional)
  const handleToggleListening = async () => {
    setSttNotice(null);

    if (sttMode === "whisper" && mediaRecorderSupported) {
      if (isListening && mediaRecorderRef.current) {
        mediaRecorderRef.current.stop();
        setIsListening(false);
        return;
      }

      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        audioChunksRef.current = [];
        const recorder = new MediaRecorder(stream);

        recorder.ondataavailable = (ev) => {
          if (ev.data && ev.data.size > 0) {
            audioChunksRef.current.push(ev.data);
          }
        };

        recorder.onstop = async () => {
          stream.getTracks().forEach((t) => t.stop());
          const blob = new Blob(audioChunksRef.current, {
            type: recorder.mimeType || "audio/webm",
          });
          if (blob.size === 0) return;
          try {
            const res = await transcribeMutation.mutateAsync({
              audioBlob: blob,
              filename: "dictation.webm",
              language: "auto",
            });
            setDetectedLang(res.detected_language);
            if (res.no_speech_detected || !res.transcript.trim()) {
              setSttNotice("No speech detected in recording. Please try speaking closer to the microphone.");
            } else {
              setTranscript((prev) => (prev.trim() ? `${prev.trim()} ${res.transcript}` : res.transcript));
            }
          } catch (err: any) {
            setSttNotice(err?.message || "Server Whisper STT unavailable (HTTP 503). You can edit the transcript manually.");
          }
        };

        mediaRecorderRef.current = recorder;
        recorder.start();
        setIsListening(true);
      } catch {
        setSttNotice("Microphone permission denied or unavailable. Please type or edit the transcript manually.");
        setIsListening(false);
      }
      return;
    }

    if (!speechSupported || !recognitionRef.current) return;

    if (isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
    } else {
      try {
        recognitionRef.current.start();
        setIsListening(true);
      } catch {
        setIsListening(false);
      }
    }
  };

  // Run safety evaluation
  const evaluateDraftSafety = async (items: RxDraftItem[]) => {
    if (items.length === 0) return;
    try {
      await Promise.all([
        safetyPreviewMutation.mutateAsync({
          patient_id: patientId,
          items,
          candidate_diagnoses: candidateDiagnosisCodes,
        }),
        indicationMutation.mutateAsync({
          patient_id: patientId,
          items,
          candidate_diagnoses: candidateDiagnosisCodes,
        }),
      ]);
    } catch {
      // Handled by mutation error state
    }
  };

  // Parse dictation transcript into structured items
  const handleParsePrescription = async () => {
    if (!transcript.trim()) return;
    try {
      const parsed = await parseMutation.mutateAsync({
        prompt: transcript,
        patient_id: patientId,
        purpose: "DOCTOR_VOICE_RX",
      });

      // Map parsed items to draft items
      const newItems: RxDraftItem[] = parsed.medications.map((item, idx) => {
        // Find matching formulary medication if available
        let matchedId = item.matched_medication_id;
        if (!matchedId && formularyMedications.length > 0) {
          const match = formularyMedications.find(
            (f) =>
              f.name.toLowerCase().includes(item.raw_drug_mention.toLowerCase()) ||
              item.raw_drug_mention.toLowerCase().includes(f.name.toLowerCase()) ||
              f.generic_name.toLowerCase().includes(item.raw_drug_mention.toLowerCase())
          );
          if (match) matchedId = match.id;
        }

        return {
          raw_drug_mention: item.raw_drug_mention,
          matched_medication_id: matchedId || `formulary-${idx + 1}`,
          dose_mg_per_administration: item.dose_mg_per_administration || 500,
          doses_per_day: item.doses_per_day || 3,
          frequency_label: item.frequency_label || "TDS",
          duration_days: item.duration_days || 5,
          route: item.route || "ORAL",
          instructions: item.instructions || "After meals",
        };
      });

      setDraftItems(newItems);
      // Immediately evaluate safety
      await evaluateDraftSafety(newItems);
    } catch {
      // Handled by mutation error
    }
  };

  // Add manual draft item
  const handleAddManualItem = () => {
    const defaultMed = formularyMedications[0];
    const newItem: RxDraftItem = {
      raw_drug_mention: defaultMed?.name || "Paracetamol 500mg",
      matched_medication_id: defaultMed?.id || "med-default",
      dose_mg_per_administration: 500,
      doses_per_day: 3,
      frequency_label: "TDS",
      duration_days: 5,
      route: "ORAL",
      instructions: "After meals",
    };
    const updated = [...draftItems, newItem];
    setDraftItems(updated);
    evaluateDraftSafety(updated);
  };

  // Remove draft item
  const handleRemoveItem = (index: number) => {
    const updated = draftItems.filter((_, i) => i !== index);
    setDraftItems(updated);
    if (updated.length > 0) {
      evaluateDraftSafety(updated);
    }
  };

  // Update item field
  const handleUpdateItem = (index: number, field: keyof RxDraftItem, value: any) => {
    const updated = draftItems.map((item, i) => {
      if (i === index) {
        return { ...item, [field]: value };
      }
      return item;
    });
    setDraftItems(updated);
  };

  // 1-Click Replace with recommended alternative
  const handleReplaceWithAlternative = (
    itemIndex: number,
    alternative: RecommendedAlternative
  ) => {
    const updated = draftItems.map((item, idx) => {
      if (idx === itemIndex) {
        return {
          ...item,
          raw_drug_mention: alternative.name,
          matched_medication_id: alternative.matched_medication_id || item.matched_medication_id,
          frequency_label: alternative.frequency || item.frequency_label,
          route: alternative.route || item.route,
          instructions: alternative.rationale || item.instructions,
        };
      }
      return item;
    });
    setDraftItems(updated);
    evaluateDraftSafety(updated);
  };

  // Safety gate checks
  const safetyResult: RxSafetyValidationResult | undefined = safetyPreviewMutation.data;
  const indicationResult: IndicationAdvisoryResult | undefined = indicationMutation.data;

  const commitCheck = canCommitPrescription(safetyResult, overrideReason);
  const isHardBlocked = safetyResult ? hasHardContraindications(safetyResult.alerts) : false;
  const isSoftBlocked = safetyResult
    ? safetyResult.requires_override || hasSoftBlockingAlerts(safetyResult.alerts)
    : false;
  const overrideValid = isValidOverrideReason(overrideReason);

  // Commit prescription
  const handleCommit = async () => {
    if (!commitCheck.canCommit || draftItems.length === 0) return;

    try {
      const res = await commitMutation.mutateAsync({
        patient_id: patientId,
        items: draftItems,
        candidate_diagnoses: candidateDiagnosisCodes,
        override_reason: overrideReason.trim() || null,
      });

      setCommitSuccess(
        `Successfully committed ${res.prescription_ids.length} prescription item(s) to clinical record.`
      );
      setDraftItems([]);
      setTranscript("");
      setOverrideReason("");
    } catch {
      // Handled by commit mutation
    }
  };

  return (
    <div className="space-y-6">
      {/* 1. Header & Dictation Controls */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div className="flex items-center space-x-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-100 text-emerald-700">
              <Mic className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="font-bold text-slate-900 text-lg">
                  Voice Prescription &amp; 6-Stage Safety Gate
                </h3>
                <span className="rounded-md bg-emerald-100 px-2 py-0.5 text-xs font-semibold text-emerald-800">
                  Offline Whisper STT + LLM Parser
                </span>
                {detectedLang && (
                  <span className="rounded-md bg-sky-100 px-2 py-0.5 text-xs font-semibold text-sky-800 uppercase">
                    Lang: {detectedLang}
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-500">
                Dictate natural clinical prescriptions (English / Hindi / Hinglish). Transcribed locally via offline faster-whisper, then verified by the 6-Stage Safety Gate before signing.
              </p>
            </div>
          </div>

          <div className="flex items-center space-x-2">
            {mediaRecorderSupported && speechSupported && (
              <button
                type="button"
                disabled={isListening || transcribeMutation.isPending}
                onClick={() => setSttMode((m) => (m === "whisper" ? "webspeech" : "whisper"))}
                className="rounded-md border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] font-semibold text-slate-600 hover:bg-slate-100"
                title="Switch between Offline Server Whisper and Browser Web Speech API"
              >
                Mode: {sttMode === "whisper" ? "Local Whisper" : "Browser Speech"}
              </button>
            )}
            {mediaRecorderSupported || speechSupported ? (
              <Button
                type="button"
                variant={isListening ? "primary" : "outline"}
                size="sm"
                disabled={transcribeMutation.isPending}
                onClick={handleToggleListening}
                className={`gap-2 text-xs font-semibold ${
                  isListening
                    ? "bg-rose-600 hover:bg-rose-700 border-rose-600 text-white animate-pulse"
                    : "text-slate-700"
                }`}
              >
                {transcribeMutation.isPending ? (
                  <>
                    <RefreshCw className="h-4 w-4 animate-spin text-emerald-600" />
                    <span>Transcribing (Whisper)...</span>
                  </>
                ) : isListening ? (
                  <>
                    <MicOff className="h-4 w-4" />
                    <span>Stop &amp; Transcribe</span>
                  </>
                ) : (
                  <>
                    <Mic className="h-4 w-4 text-emerald-600" />
                    <span>Start Voice Dictation</span>
                  </>
                )}
              </Button>
            ) : (
              <span className="text-xs text-slate-400 bg-slate-100 px-2.5 py-1 rounded-md">
                Microphone API not supported in this browser; use editable transcript.
              </span>
            )}
          </div>
        </div>
        {sttNotice && (
          <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
            {sttNotice}
          </div>
        )}

        {/* 2. Dictation Transcript & Parser */}
        <div className="mt-4 space-y-3">
          <label className="block text-xs font-bold uppercase tracking-wider text-slate-600">
            Clinical Dictation Transcript
          </label>
          <div className="relative">
            <textarea
              rows={3}
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              placeholder="Dictate or type prescription here... e.g., 'Tab Paracetamol 500mg PO TDS for 5 days. Tab Amoxicillin 500mg PO BD for 7 days.'"
              className="w-full rounded-xl border border-slate-300 p-3 text-sm focus:border-emerald-500 focus:outline-hidden"
            />
            {isListening && (
              <div className="absolute right-3 top-3 flex items-center space-x-1.5 rounded-full bg-rose-50 px-2 py-0.5 border border-rose-200">
                <span className="h-2 w-2 rounded-full bg-rose-500 animate-ping" />
                <span className="text-[11px] font-bold text-rose-700 uppercase">Live Pulse</span>
              </div>
            )}
          </div>

          <div className="flex items-center justify-between pt-1">
            <div className="flex items-center gap-2">
              <span className="text-xs text-slate-500">Quick Template:</span>
              <button
                type="button"
                onClick={() =>
                  setTranscript(
                    "Tab Paracetamol 500mg PO TDS for 5 days. Tab Amoxicillin 500mg PO BD for 7 days."
                  )
                }
                className="text-xs text-sky-600 hover:underline"
              >
                Fever/Infection Regimen
              </button>
            </div>

            <Button
              variant="primary"
              size="sm"
              onClick={handleParsePrescription}
              disabled={!transcript.trim() || parseMutation.isPending}
              className="gap-1.5"
            >
              {parseMutation.isPending ? (
                <>
                  <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                  <span>Parsing Rx (NLP)...</span>
                </>
              ) : (
                <>
                  <Sparkles className="h-3.5 w-3.5" />
                  <span>Parse Prescription</span>
                </>
              )}
            </Button>
          </div>
        </div>
      </div>

      {/* 3. Fail-Closed Error Notice */}
      {(parseMutation.isError || safetyPreviewMutation.isError || commitMutation.isError) && (
        <UnavailableServiceNotice
          serviceName="Prescription NLP & 6-Stage Safety Gate"
          errorDetail={
            (parseMutation.error as any)?.message ||
            (safetyPreviewMutation.error as any)?.message ||
            (commitMutation.error as any)?.message ||
            "Safety evaluation or commit service returned an error. Fail closed mode active."
          }
        />
      )}

      {/* 4. Commit Success Banner */}
      {commitSuccess && (
        <div className="rounded-xl border border-emerald-300 bg-emerald-50 p-4 text-emerald-900 shadow-xs flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <CheckCircle2 className="h-5 w-5 text-emerald-600 shrink-0" />
            <span className="text-sm font-semibold">{commitSuccess}</span>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={() => setCommitSuccess(null)}
            className="text-xs h-7 text-emerald-800 border-emerald-300 bg-white"
          >
            Dismiss
          </Button>
        </div>
      )}

      {/* 5. Draft Prescription Table */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
        <div className="flex items-center justify-between border-b border-slate-200 pb-3">
          <div className="flex items-center space-x-2">
            <Layers className="h-4 w-4 text-slate-500" />
            <h4 className="font-bold text-slate-800 text-sm uppercase tracking-wider">
              Draft Prescription Items ({draftItems.length})
            </h4>
          </div>

          <div className="flex items-center space-x-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleAddManualItem}
              className="gap-1 h-7 text-xs"
            >
              <Plus className="h-3 w-3" />
              <span>Add Item</span>
            </Button>
            {draftItems.length > 0 && (
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => evaluateDraftSafety(draftItems)}
                disabled={safetyPreviewMutation.isPending}
                className="gap-1 h-7 text-xs"
              >
                <RefreshCw
                  className={`h-3 w-3 ${safetyPreviewMutation.isPending ? "animate-spin" : ""}`}
                />
                <span>Re-Evaluate Safety</span>
              </Button>
            )}
          </div>
        </div>

        {draftItems.length === 0 ? (
          <div className="py-8 text-center text-slate-400 text-xs">
            No draft prescription items. Dictate or type a prescription above, or click &ldquo;Add Item&rdquo;.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-700">
              <thead className="bg-slate-50 text-[11px] font-semibold text-slate-500 uppercase">
                <tr>
                  <th className="py-2.5 px-3">Medication</th>
                  <th className="py-2.5 px-3">Dose (mg)</th>
                  <th className="py-2.5 px-3">Freq</th>
                  <th className="py-2.5 px-3">Route</th>
                  <th className="py-2.5 px-3">Duration (d)</th>
                  <th className="py-2.5 px-3">Instructions</th>
                  <th className="py-2.5 px-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {draftItems.map((item, idx) => (
                  <tr key={idx} className="hover:bg-slate-50/50">
                    <td className="py-2.5 px-3">
                      <Input
                        type="text"
                        value={item.raw_drug_mention}
                        onChange={(e) =>
                          handleUpdateItem(idx, "raw_drug_mention", e.target.value)
                        }
                        className="h-7 text-xs font-medium"
                      />
                    </td>
                    <td className="py-2.5 px-3 w-24">
                      <Input
                        type="number"
                        value={item.dose_mg_per_administration}
                        onChange={(e) =>
                          handleUpdateItem(
                            idx,
                            "dose_mg_per_administration",
                            Number(e.target.value)
                          )
                        }
                        className="h-7 text-xs font-mono"
                      />
                    </td>
                    <td className="py-2.5 px-3 w-24">
                      <Input
                        type="text"
                        value={item.frequency_label}
                        onChange={(e) =>
                          handleUpdateItem(idx, "frequency_label", e.target.value)
                        }
                        className="h-7 text-xs font-mono uppercase"
                      />
                    </td>
                    <td className="py-2.5 px-3 w-24">
                      <Input
                        type="text"
                        value={item.route}
                        onChange={(e) => handleUpdateItem(idx, "route", e.target.value)}
                        className="h-7 text-xs uppercase"
                      />
                    </td>
                    <td className="py-2.5 px-3 w-20">
                      <Input
                        type="number"
                        value={item.duration_days}
                        onChange={(e) =>
                          handleUpdateItem(idx, "duration_days", Number(e.target.value))
                        }
                        className="h-7 text-xs font-mono"
                      />
                    </td>
                    <td className="py-2.5 px-3">
                      <Input
                        type="text"
                        value={item.instructions || ""}
                        onChange={(e) =>
                          handleUpdateItem(idx, "instructions", e.target.value)
                        }
                        className="h-7 text-xs"
                      />
                    </td>
                    <td className="py-2.5 px-2 text-right">
                      <button
                        type="button"
                        onClick={() => handleRemoveItem(idx)}
                        className="text-slate-400 hover:text-rose-600 p-1"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* 6. 6-Stage Fail-Closed Safety Preview Card */}
      {safetyResult && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
          <div className="flex items-center justify-between border-b border-slate-200 pb-3">
            <div className="flex items-center space-x-2">
              {safetyResult.alerts.length === 0 ? (
                <ShieldCheck className="h-5 w-5 text-emerald-600" />
              ) : isHardBlocked ? (
                <AlertOctagon className="h-5 w-5 text-rose-600 animate-pulse" />
              ) : (
                <AlertTriangle className="h-5 w-5 text-amber-600" />
              )}
              <h4 className="font-bold text-slate-800 text-sm uppercase tracking-wider">
                6-Stage Medication Safety Evaluation
              </h4>
            </div>

            <span
              className={`rounded px-2.5 py-0.5 text-xs font-bold ${
                isHardBlocked
                  ? "bg-rose-100 text-rose-800"
                  : isSoftBlocked
                  ? "bg-amber-100 text-amber-800"
                  : "bg-emerald-100 text-emerald-800"
              }`}
            >
              {isHardBlocked
                ? "HARD CONTRAINDICATION (BLOCKED)"
                : isSoftBlocked
                ? "CLINICAL OVERRIDE REQUIRED"
                : "ALL 6 STAGES PASSED"}
            </span>
          </div>

          {safetyResult.alerts.length === 0 ? (
            <div className="flex items-center gap-2 rounded-xl bg-emerald-50 p-4 text-xs font-semibold text-emerald-800 border border-emerald-200">
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
              <span>Formulary Lock, Allergies, DDIs, Max Daily Doses, and Contraindications verified clean.</span>
            </div>
          ) : (
            <div className="space-y-3">
              {safetyResult.alerts.map((alert: SafetyAlert, idx: number) => {
                const isHard = alert.severity === "contraindicated";

                return (
                  <div
                    key={idx}
                    className={`rounded-xl border p-4 space-y-2 text-xs ${
                      isHard
                        ? "border-rose-300 bg-rose-50/70 text-rose-950"
                        : "border-amber-300 bg-amber-50/70 text-amber-950"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        <span
                          className={`rounded px-1.5 py-0.2 font-mono text-[10px] font-bold uppercase ${
                            isHard ? "bg-rose-200 text-rose-900" : "bg-amber-200 text-amber-900"
                          }`}
                        >
                          Stage {alert.stage}: {alert.alert_type}
                        </span>
                        <span className="font-bold text-sm">{alert.title}</span>
                      </div>
                      <span
                        className={`rounded px-2 py-0.5 font-bold uppercase text-[10px] ${
                          isHard ? "bg-rose-600 text-white" : "bg-amber-500 text-white"
                        }`}
                      >
                        {alert.severity}
                      </span>
                    </div>

                    <p className="leading-relaxed">{alert.description}</p>

                    {alert.clinical_rationale && (
                      <p className="italic text-[11px] opacity-90">
                        Rationale: {alert.clinical_rationale}
                      </p>
                    )}

                    {alert.management_recommendation && (
                      <p className="font-medium text-[11px]">
                        Guidance: {alert.management_recommendation}
                      </p>
                    )}

                    {/* 1-Click Replacement Buttons */}
                    {alert.recommended_alternatives &&
                      alert.recommended_alternatives.length > 0 && (
                        <div className="pt-2 border-t border-slate-200/50 flex flex-wrap items-center gap-2">
                          <span className="text-[11px] font-bold">1-Click Safe Alternatives:</span>
                          {alert.recommended_alternatives.map((alt, altIdx) => (
                            <Button
                              key={altIdx}
                              size="sm"
                              variant="outline"
                              onClick={() => handleReplaceWithAlternative(0, alt)}
                              className="h-6 text-[11px] bg-white border-emerald-300 text-emerald-800 hover:bg-emerald-50 gap-1"
                            >
                              <CheckCircle2 className="h-3 w-3 text-emerald-600" />
                              <span>Switch to {alt.name}</span>
                            </Button>
                          ))}
                        </div>
                      )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* 7. Positive ICD-10 Indication Concordance Advisory Card */}
      {indicationResult && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3">
          <div className="flex items-center justify-between border-b border-slate-200 pb-2">
            <h4 className="font-bold text-slate-800 text-sm uppercase tracking-wider">
              ICD-10 Positive Indication Concordance Advisory
            </h4>
            <span className="text-xs text-slate-500">
              Evaluated {indicationResult.evaluated_items_count} item(s)
            </span>
          </div>

          <div className="space-y-2">
            {indicationResult.advisories.map((adv, idx) => (
              <div
                key={idx}
                className="flex items-start justify-between rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-slate-900">{adv.medication_name}</span>
                    <span className="text-slate-400">({adv.drug_class})</span>
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                        adv.concordance_status === "CONCORDANT"
                          ? "bg-emerald-100 text-emerald-800"
                          : adv.concordance_status === "needs_human_source"
                          ? "bg-slate-200 text-slate-700"
                          : "bg-amber-100 text-amber-800"
                      }`}
                    >
                      {adv.concordance_status}
                    </span>
                  </div>
                  <p className="mt-1 text-slate-600">{adv.advisory_message}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 8. Prescriber Clinical Override Textarea (Enforcing >= 20 chars) */}
      {isSoftBlocked && !isHardBlocked && (
        <div className="rounded-2xl border border-amber-300 bg-amber-50/60 p-5 shadow-xs space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <ShieldAlert className="h-4 w-4 text-amber-600" />
              <h5 className="font-bold text-amber-950 text-xs uppercase tracking-wider">
                Stage 6: Prescriber Clinical Override Required
              </h5>
            </div>
            <span
              className={`font-mono text-xs font-bold ${
                overrideValid ? "text-emerald-700" : "text-amber-700"
              }`}
            >
              {overrideReason.trim().length} / 20 characters required
            </span>
          </div>

          <p className="text-xs text-amber-800 leading-relaxed">
            Prescription triggers non-fatal safety alerts. Per clinical governance, enter a patient-specific clinical justification (minimum 20 characters) explaining why benefit outweighs risk.
          </p>

          <textarea
            rows={3}
            value={overrideReason}
            onChange={(e) => setOverrideReason(e.target.value)}
            placeholder="Document detailed clinical justification (e.g., 'Patient monitored inpatient with daily creatinine; benefit outweighs mild drug-drug interaction risk')..."
            className="w-full rounded-xl border border-amber-300 bg-white p-3 text-xs focus:border-amber-500 focus:outline-hidden"
          />

          {!overrideValid && overrideReason.trim().length > 0 && (
            <p className="text-[11px] text-rose-600 font-medium">
              Override reason is too short ({overrideReason.trim().length} chars). At least 20 characters required.
            </p>
          )}
        </div>
      )}

      {/* 9. Atomic Commit Section */}
      <div className="flex items-center justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div>
          <span className="block text-sm font-bold text-slate-900">
            Atomic Prescription Commit
          </span>
          <p className="text-xs text-slate-500">
            Re-verifies all 6 safety stages in database transaction; writes immutable audit logs.
          </p>
        </div>

        <Button
          variant="primary"
          size="sm"
          onClick={handleCommit}
          disabled={
            draftItems.length === 0 ||
            !commitCheck.canCommit ||
            commitMutation.isPending
          }
          className="gap-2"
        >
          {commitMutation.isPending ? (
            <>
              <RefreshCw className="h-4 w-4 animate-spin" />
              <span>Committing...</span>
            </>
          ) : (
            <>
              <Send className="h-4 w-4" />
              <span>Commit Prescription</span>
            </>
          )}
        </Button>
      </div>
    </div>
  );
}
