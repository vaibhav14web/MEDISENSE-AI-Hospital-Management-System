"use client";

import React, { useState, useMemo } from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Plus,
  Trash2,
  ShieldAlert,
  Sparkles,
  Info,
  ChevronRight,
  Stethoscope,
  Send,
  RefreshCw,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  isInsufficientSymptomContext,
  LOW_SPECIFICITY_WARNING_MESSAGE,
  formatDeltaLogOdds,
  computePredictedLogit,
  resolveHinglishSymptom,
  ResolvedSymptom,
} from "@/lib/doctor-safety";
import { usePredictSymptoms, useReviewPrediction } from "@/hooks/useDoctor";
import type {
  DoctorSymptomItem,
  HepaticRiskResult,
  DiseasePredictionCandidate,
  ML1SymptomPredictionOutput,
  PredictionReviewRequest,
} from "@/types/doctor";
import { UnavailableServiceNotice } from "@/components/clinical/UnavailableServiceNotice";

interface Ml1SymptomStudioProps {
  patientId: string;
  initialSymptoms?: DoctorSymptomItem[];
  hepaticRisk?: HepaticRiskResult | null;
  pltVal?: number | null;
}

const COMMON_SYMPTOM_SUGGESTIONS = [
  { label: "High Fever (tez bukhar)", value: "high_fever", hinglish: "tez bukhar" },
  { label: "Headache (sir dard)", value: "headache", hinglish: "sir dard" },
  { label: "Cough (khansi)", value: "cough", hinglish: "khansi" },
  { label: "Vomiting (ulti)", value: "vomiting", hinglish: "ulti" },
  { label: "Abdominal Pain (pet dard)", value: "abdominal_pain", hinglish: "pet dard" },
  { label: "Dizziness (chakkar)", value: "dizziness", hinglish: "chakkar" },
  { label: "Body Ache (badan dard)", value: "muscle_pain", hinglish: "badan dard" },
  { label: "Fatigue (thakan)", value: "fatigue", hinglish: "thakan" },
  { label: "Breathlessness (saans phoolna)", value: "breathlessness", hinglish: "saans phoolna" },
  { label: "Diarrhoea (loose motions)", value: "diarrhoea", hinglish: "loose motions" },
  { label: "Chest Pain (chhati me dard)", value: "chest_pain", hinglish: "chhati me dard" },
  { label: "Chills (thand lagna)", value: "chills", hinglish: "thand lagna" },
  { label: "Joint Pain (jodon me dard)", value: "joint_pain", hinglish: "jodon me dard" },
  { label: "Itching (khujli)", value: "itching", hinglish: "khujli" },
];

export function Ml1SymptomStudio({
  patientId,
  initialSymptoms = [],
  hepaticRisk,
  pltVal,
}: Ml1SymptomStudioProps) {
  // Symptom chips state
  const [symptomChips, setSymptomChips] = useState<ResolvedSymptom[]>(() => {
    return initialSymptoms.map((s) => resolveHinglishSymptom(s.symptom_name));
  });
  const [inputTerm, setInputTerm] = useState("");
  const [selectedCandidate, setSelectedCandidate] = useState<DiseasePredictionCandidate | null>(null);

  // Sign-off modal state
  const [showSignOffModal, setShowSignOffModal] = useState(false);
  const [signOffAction, setSignOffAction] = useState<"APPROVE" | "MODIFY" | "REJECT">("APPROVE");
  const [signOffIcd10, setSignOffIcd10] = useState("");
  const [signOffDiseaseName, setSignOffDiseaseName] = useState("");
  const [signOffNotes, setSignOffNotes] = useState("");
  const [signOffSuccess, setSignOffSuccess] = useState<string | null>(null);

  // Mutations
  const predictMutation = usePredictSymptoms();
  const reviewMutation = useReviewPrediction(patientId);

  // Extracted symptom names
  const activeSymptoms = useMemo(
    () => symptomChips.map((c) => c.resolvedCatalogFeature),
    [symptomChips]
  );

  const hasInsufficientSymptoms = isInsufficientSymptomContext(activeSymptoms);

  // Check if Acute Febrile Hepatic Guard should trigger
  const isFebrileSymptomPresent = activeSymptoms.some(
    (s) => s === "high_fever" || s === "mild_fever" || s === "chills" || s.includes("fever")
  );
  const isThrombocytopenic = pltVal !== undefined && pltVal !== null && pltVal < 150000;
  const isHepaticSuppressed =
    hepaticRisk?.is_ood_suppressed ||
    hepaticRisk?.status === "SUPPRESSED_OOD_FEBRILE" ||
    (isFebrileSymptomPresent && isThrombocytopenic);

  // Add symptom chip
  const handleAddSymptom = (term: string) => {
    const trimmed = term.trim();
    if (!trimmed) return;
    const resolved = resolveHinglishSymptom(trimmed);
    if (!symptomChips.some((c) => c.resolvedCatalogFeature === resolved.resolvedCatalogFeature)) {
      setSymptomChips((prev) => [...prev, resolved]);
    }
    setInputTerm("");
  };

  // Remove symptom chip
  const handleRemoveSymptom = (feature: string) => {
    setSymptomChips((prev) => prev.filter((c) => c.resolvedCatalogFeature !== feature));
  };

  // Run ML-1 prediction
  const handleRunPrediction = async () => {
    if (activeSymptoms.length === 0) return;
    try {
      const result = await predictMutation.mutateAsync({
        symptoms: activeSymptoms,
        top_k: 5,
        apply_inference_dropout: false,
      });
      if (result.top_predictions && result.top_predictions.length > 0) {
        setSelectedCandidate(result.top_predictions[0]);
      }
    } catch {
      // Handled by mutation error state
    }
  };

  // Open sign-off
  const handleOpenSignOff = (candidate: DiseasePredictionCandidate) => {
    setSelectedCandidate(candidate);
    setSignOffIcd10(candidate.icd10_code);
    setSignOffDiseaseName(candidate.disease);
    setSignOffAction("APPROVE");
    setSignOffNotes("");
    setShowSignOffModal(true);
  };

  // Submit sign-off
  const handleSubmitSignOff = async () => {
    if (!selectedCandidate) return;
    const predictionId =
      predictMutation.data?.model_id || `pred-${Date.now()}`;

    const payload: PredictionReviewRequest = {
      patient_id: patientId,
      action: signOffAction,
      diagnosis_code: signOffIcd10,
      diagnosis_name: signOffDiseaseName,
      review_notes: signOffNotes.trim() || null,
    };

    try {
      await reviewMutation.mutateAsync({
        predictionId,
        payload,
      });
      setSignOffSuccess(`Signed off diagnosis: ${signOffDiseaseName} (${signOffIcd10})`);
      setShowSignOffModal(false);
    } catch (err: any) {
      // Error handled by mutation
    }
  };

  const predictionData: ML1SymptomPredictionOutput | undefined = predictMutation.data;

  return (
    <div className="space-y-6">
      {/* 1. Header & Disclaimers */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div className="flex items-center space-x-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-100 text-violet-700">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="font-bold text-slate-900 text-lg">
                  ML-1 AI Diagnostic Studio
                </h3>
                <span className="rounded-md bg-violet-100 px-2 py-0.5 text-xs font-semibold text-violet-800">
                  41-Class XGBoost + TreeSHAP
                </span>
              </div>
              <p className="text-xs text-slate-500">
                Calculates explainable Shapley feature attributions (Δ log-odds relative to E[f(x)] base).
              </p>
            </div>
          </div>

          <div className="flex items-center space-x-2">
            <Button
              variant="primary"
              size="sm"
              onClick={handleRunPrediction}
              disabled={activeSymptoms.length === 0 || predictMutation.isPending}
              className="gap-2"
            >
              {predictMutation.isPending ? (
                <>
                  <RefreshCw className="h-4 w-4 animate-spin" />
                  <span>Computing SHAP...</span>
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  <span>Run ML-1 TreeSHAP</span>
                </>
              )}
            </Button>
          </div>
        </div>

        {/* Clinical Disclaimer per AGENTS.md */}
        <div className="mt-4 flex items-center gap-2 rounded-lg bg-slate-50 p-3 text-xs text-slate-600 border border-slate-200">
          <Info className="h-4 w-4 text-slate-400 shrink-0" />
          <span>
            <strong>Clinical Safety Protocol:</strong> AI outputs are non-diagnostic statistical rankings of &ldquo;possible causes &amp; urgency&rdquo;. Never a machine diagnosis. Physician oversight is mandatory.
          </span>
        </div>
      </div>

      {/* 2. Hepatic OOD Suppression Notice (if active) */}
      {isHepaticSuppressed && (
        <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-amber-900 shadow-xs">
          <div className="flex items-start gap-3">
            <ShieldAlert className="h-5 w-5 text-amber-600 shrink-0 mt-0.5 animate-pulse" />
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <h5 className="font-semibold text-sm text-amber-950">
                  ML-2A Chronic Hepatic Risk Model Suppressed (OOD Acute Febrile Guard Active)
                </h5>
                <span className="rounded bg-amber-200 px-2 py-0.5 text-[10px] font-bold text-amber-800 uppercase tracking-wide">
                  OOD Suppressed
                </span>
              </div>
              <p className="text-xs text-amber-800 leading-relaxed">
                Acute febrile features with low platelets (PLT: {pltVal ? `${pltVal} /µL` : "Low"} &lt; 150k) detected. Acute systemic infection induces transient transaminitis; ML-2A chronic hepatic fibrosis/cirrhosis prediction is deactivated to prevent false-positive escalations.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* 3. Symptom Input & Multi-Select Chips with Hinglish Resolution */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
        <div>
          <label className="block text-xs font-bold uppercase tracking-wider text-slate-600">
            Selected Clinical Symptoms ({symptomChips.length})
          </label>
          <p className="text-xs text-slate-500 mt-0.5">
            Type clinical symptoms or colloquial Hinglish terms (e.g. &ldquo;sir dard&rdquo;, &ldquo;tez bukhar&rdquo;, &ldquo;pet dard&rdquo;).
          </p>
        </div>

        {/* Input box */}
        <div className="flex items-center gap-2">
          <Input
            type="text"
            placeholder="Type symptom (e.g. sir dard, tez bukhar, chest pain, nausea)..."
            value={inputTerm}
            onChange={(e) => setInputTerm(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                handleAddSymptom(inputTerm);
              }
            }}
            className="flex-1 text-sm"
          />
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => handleAddSymptom(inputTerm)}
            disabled={!inputTerm.trim()}
            className="gap-1.5"
          >
            <Plus className="h-4 w-4" />
            <span>Add</span>
          </Button>
        </div>

        {/* Selected Chips */}
        <div className="flex flex-wrap items-center gap-2 pt-1">
          {symptomChips.length === 0 ? (
            <p className="text-xs italic text-slate-400">No symptoms added yet. Pick from suggestions below or enter text.</p>
          ) : (
            symptomChips.map((chip) => (
              <span
                key={chip.resolvedCatalogFeature}
                className="inline-flex items-center gap-1.5 rounded-full border border-sky-200 bg-sky-50 px-3 py-1 text-xs font-semibold text-sky-900 shadow-2xs"
              >
                <span>{chip.resolvedCatalogFeature.replace(/_/g, " ")}</span>
                {chip.isHinglish && (
                  <span className="rounded-full bg-violet-100 px-1.5 py-0.2 text-[10px] font-bold text-violet-700">
                    from &ldquo;{chip.original}&rdquo;
                  </span>
                )}
                <button
                  type="button"
                  onClick={() => handleRemoveSymptom(chip.resolvedCatalogFeature)}
                  className="rounded-full p-0.5 text-sky-600 hover:bg-sky-200 hover:text-sky-900"
                >
                  <Trash2 className="h-3 w-3" />
                </button>
              </span>
            ))
          )}
        </div>

        {/* Quick Suggestion Pills */}
        <div className="pt-2 border-t border-slate-100">
          <p className="text-[11px] font-semibold text-slate-500 mb-2">Quick Add Common Symptoms &amp; Hinglish Synonyms:</p>
          <div className="flex flex-wrap gap-1.5">
            {COMMON_SYMPTOM_SUGGESTIONS.map((item) => {
              const isSelected = symptomChips.some((c) => c.resolvedCatalogFeature === item.value);
              return (
                <button
                  key={item.value}
                  type="button"
                  disabled={isSelected}
                  onClick={() => handleAddSymptom(item.hinglish)}
                  className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors ${
                    isSelected
                      ? "border-slate-200 bg-slate-100 text-slate-400 cursor-not-allowed"
                      : "border-slate-200 bg-white text-slate-700 hover:border-sky-300 hover:bg-sky-50"
                  }`}
                >
                  + {item.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* Low Specificity Warning (< 2 symptoms) */}
        {hasInsufficientSymptoms && (
          <div className="rounded-xl border border-amber-300 bg-amber-50/80 p-3.5 text-amber-900">
            <div className="flex items-start gap-2.5">
              <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
              <div className="text-xs space-y-1">
                <span className="font-bold">Low Symptom Specificity Warning:</span>
                <p className="text-amber-800 leading-relaxed">
                  {LOW_SPECIFICITY_WARNING_MESSAGE}
                </p>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* 4. Fail-Closed Error State (HTTP 503) */}
      {predictMutation.isError && (
        <UnavailableServiceNotice
          serviceName="ML-1 Symptom Classifier & TreeSHAP Engine"
          errorDetail={
            (predictMutation.error as any)?.message ||
            "ML-1 XGBoost artifact or SHAP TreeExplainer is unavailable. Per clinical governance, fail closed mode is active."
          }
          onRetry={handleRunPrediction}
        />
      )}

      {/* 5. Sign-Off Confirmation Banner */}
      {signOffSuccess && (
        <div className="rounded-xl border border-emerald-300 bg-emerald-50 p-4 text-emerald-900 shadow-xs flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <CheckCircle2 className="h-5 w-5 text-emerald-600 shrink-0" />
            <span className="text-sm font-semibold">{signOffSuccess}</span>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={() => setSignOffSuccess(null)}
            className="text-xs h-7 text-emerald-800 border-emerald-300 bg-white"
          >
            Dismiss
          </Button>
        </div>
      )}

      {/* 6. Prediction Results & TreeSHAP Explainability */}
      {predictionData && predictionData.top_predictions && predictionData.top_predictions.length > 0 && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-bold uppercase tracking-wider text-slate-700">
              Possible Causes &amp; Urgency Ranking (Non-Diagnostic)
            </h4>
            <span className="text-xs text-slate-400">
              Select a candidate to inspect TreeSHAP feature attributions
            </span>
          </div>

          {predictionData.suggested_discriminating_symptoms &&
            predictionData.suggested_discriminating_symptoms.length > 0 && (
              <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-3.5 space-y-2">
                <p className="text-xs font-semibold text-amber-900">
                  Suggested Discriminating Follow-Up Symptoms (click to add &amp; refine):
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {predictionData.suggested_discriminating_symptoms.map((sym) => (
                    <button
                      key={sym}
                      type="button"
                      onClick={() => handleAddSymptom(sym)}
                      className="rounded-full border border-amber-300 bg-white px-2.5 py-1 text-xs font-medium text-amber-900 hover:bg-amber-100 transition"
                    >
                      + {sym.replace(/_/g, " ")}
                    </button>
                  ))}
                </div>
              </div>
            )}

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            {/* Candidate List (1/3 col) */}
            <div className="space-y-2 lg:col-span-1">
              {predictionData.top_predictions.map((candidate, idx) => {
                const isSelected = selectedCandidate?.class_index === candidate.class_index;
                const percentStr = `${Math.round(candidate.probability * 100)}%`;

                return (
                  <div
                    key={candidate.class_index}
                    onClick={() => setSelectedCandidate(candidate)}
                    className={`cursor-pointer rounded-xl border p-4 transition-all ${
                      isSelected
                        ? "border-violet-500 bg-violet-50/70 shadow-sm ring-1 ring-violet-400"
                        : "border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50/60"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        <span className="flex h-6 w-6 items-center justify-center rounded-full bg-slate-100 font-mono text-xs font-bold text-slate-700">
                          #{idx + 1}
                        </span>
                        <span className="font-semibold text-slate-900">
                          {candidate.display_name || candidate.disease}
                        </span>
                      </div>
                      <span className="font-mono text-xs font-bold text-violet-700 bg-violet-100 px-2 py-0.5 rounded">
                        {candidate.icd10_code}
                      </span>
                    </div>

                    <div className="mt-2 flex items-center justify-between text-xs text-slate-500">
                      <span>Statistical Assoc: {percentStr}</span>
                      <span className="font-mono text-[11px]">E[f(x)]: {candidate.base_expected_log_odds.toFixed(2)}</span>
                    </div>

                    <div className="mt-3 flex items-center justify-end">
                      <Button
                        size="sm"
                        variant={isSelected ? "primary" : "outline"}
                        onClick={(e) => {
                          e.stopPropagation();
                          handleOpenSignOff(candidate);
                        }}
                        className="h-7 text-xs gap-1"
                      >
                        <Stethoscope className="h-3 w-3" />
                        <span>Sign Off</span>
                      </Button>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* TreeSHAP Waterfall Visualization for Selected Candidate (2/3 col) */}
            <div className="lg:col-span-2">
              {selectedCandidate ? (
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
                  <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between border-b border-slate-200 pb-3 gap-2">
                    <div>
                      <div className="flex items-center gap-2">
                        <h4 className="font-bold text-slate-900 text-base">
                          {selectedCandidate.disease}
                        </h4>
                        <span className="rounded bg-violet-100 px-2 py-0.5 font-mono text-xs font-bold text-violet-800">
                          ICD-10: {selectedCandidate.icd10_code}
                        </span>
                      </div>
                      <p className="text-xs text-slate-500 mt-0.5">
                        Explainable TreeSHAP waterfall relative to base log-odds E[f(x)] = {selectedCandidate.base_expected_log_odds.toFixed(2)}
                      </p>
                    </div>

                    <div className="flex items-center space-x-2">
                      <div className="text-right">
                        <span className="block text-[11px] font-semibold text-slate-400 uppercase">
                          Predicted Logit
                        </span>
                        <span className="font-mono font-bold text-sm text-slate-800">
                          {computePredictedLogit(
                            selectedCandidate.base_expected_log_odds,
                            selectedCandidate.shap_log_odds_contributions
                          )}
                        </span>
                      </div>
                      <Button
                        variant="primary"
                        size="sm"
                        onClick={() => handleOpenSignOff(selectedCandidate)}
                        className="gap-1.5 h-8 text-xs font-semibold"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        <span>Confirm / Sign Off</span>
                      </Button>
                    </div>
                  </div>

                  {/* Waterfall Bars Container */}
                  <div className="space-y-3">
                    <div className="flex items-center justify-between text-xs text-slate-400 font-semibold uppercase tracking-wider px-1">
                      <span>Symptom Feature</span>
                      <div className="flex items-center gap-4">
                        <span className="text-rose-600">Negative Driver (–Δ)</span>
                        <span className="text-slate-400">|</span>
                        <span className="text-emerald-600">Positive Driver (+Δ)</span>
                        <span className="w-16 text-right">Log-Odds</span>
                      </div>
                    </div>

                    {selectedCandidate.shap_log_odds_contributions.map((contrib, i) => {
                      const isPositive = contrib.delta_log_odds >= 0;
                      const absDelta = Math.abs(contrib.delta_log_odds);
                      const maxScale = 5.0; // clamp scale for bar visual
                      const barPercent = Math.min(100, Math.round((absDelta / maxScale) * 100));

                      return (
                        <div
                          key={i}
                          className="flex items-center rounded-lg border border-slate-100 bg-slate-50/50 p-2.5 text-xs hover:bg-slate-50"
                        >
                          <div className="w-44 shrink-0 font-medium text-slate-800 capitalize truncate">
                            {contrib.symptom.replace(/_/g, " ")}
                            {contrib.present === 1 ? (
                              <span className="ml-1.5 rounded bg-sky-100 px-1 py-0.2 text-[10px] text-sky-800 font-bold">
                                present
                              </span>
                            ) : (
                              <span className="ml-1.5 rounded bg-slate-200 px-1 py-0.2 text-[10px] text-slate-600">
                                absent
                              </span>
                            )}
                          </div>

                          {/* Diverging Bar */}
                          <div className="relative flex-1 h-5 mx-3 bg-slate-200/50 rounded overflow-hidden flex items-center">
                            {/* Center 0 mark */}
                            <div className="absolute left-1/2 top-0 bottom-0 w-0.5 bg-slate-400 z-10" />

                            {isPositive ? (
                              <div
                                className="h-full bg-emerald-500 rounded-r transition-all"
                                style={{
                                  marginLeft: "50%",
                                  width: `${barPercent / 2}%`,
                                }}
                              />
                            ) : (
                              <div
                                className="h-full bg-rose-500 rounded-l transition-all"
                                style={{
                                  marginRight: "50%",
                                  marginLeft: `${Math.max(0, 50 - barPercent / 2)}%`,
                                  width: `${barPercent / 2}%`,
                                }}
                              />
                            )}
                          </div>

                          {/* Delta Log-Odds Numeric Value */}
                          <div
                            className={`w-16 shrink-0 text-right font-mono font-bold text-xs ${
                              isPositive ? "text-emerald-700" : "text-rose-700"
                            }`}
                          >
                            {formatDeltaLogOdds(contrib.delta_log_odds)}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ) : (
                <div className="flex h-64 items-center justify-center rounded-2xl border border-dashed border-slate-200 bg-white text-slate-400 text-sm">
                  Select a candidate to view TreeSHAP feature attributions
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* 7. Sign-Off Modal */}
      {showSignOffModal && selectedCandidate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs">
          <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-6 shadow-xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <div className="flex items-center space-x-2">
                <Stethoscope className="h-5 w-5 text-sky-600" />
                <h4 className="font-bold text-slate-900 text-base">
                  Physician Prediction Review &amp; Sign-Off
                </h4>
              </div>
              <button
                type="button"
                onClick={() => setShowSignOffModal(false)}
                className="text-slate-400 hover:text-slate-600"
              >
                <XCircle className="h-5 w-5" />
              </button>
            </div>

            <div className="space-y-3">
              <div>
                <label className="block text-xs font-bold text-slate-600 uppercase">
                  Review Action
                </label>
                <div className="mt-1 flex gap-2">
                  {(["APPROVE", "MODIFY", "REJECT"] as const).map((act) => (
                    <button
                      key={act}
                      type="button"
                      onClick={() => setSignOffAction(act)}
                      className={`flex-1 rounded-lg border py-1.5 text-xs font-semibold transition ${
                        signOffAction === act
                          ? act === "APPROVE"
                            ? "border-emerald-500 bg-emerald-50 text-emerald-800"
                            : act === "MODIFY"
                            ? "border-sky-500 bg-sky-50 text-sky-800"
                            : "border-rose-500 bg-rose-50 text-rose-800"
                          : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                      }`}
                    >
                      {act}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-600 uppercase">
                  Confirmed Diagnosis Name
                </label>
                <Input
                  type="text"
                  value={signOffDiseaseName}
                  onChange={(e) => setSignOffDiseaseName(e.target.value)}
                  className="mt-1 text-sm font-medium"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-600 uppercase">
                  ICD-10 Code
                </label>
                <Input
                  type="text"
                  value={signOffIcd10}
                  onChange={(e) => setSignOffIcd10(e.target.value)}
                  className="mt-1 font-mono text-sm font-semibold"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-600 uppercase">
                  Clinician Review Notes
                </label>
                <textarea
                  rows={3}
                  value={signOffNotes}
                  onChange={(e) => setSignOffNotes(e.target.value)}
                  placeholder="Clinical rationale, differential exclusion, or notes..."
                  className="mt-1 w-full rounded-md border border-slate-300 p-2 text-xs focus:border-sky-500 focus:outline-hidden"
                />
              </div>
            </div>

            <div className="flex items-center justify-end space-x-2 pt-3 border-t border-slate-100">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowSignOffModal(false)}
                disabled={reviewMutation.isPending}
              >
                Cancel
              </Button>
              <Button
                variant="primary"
                size="sm"
                onClick={handleSubmitSignOff}
                disabled={reviewMutation.isPending || !signOffDiseaseName.trim() || !signOffIcd10.trim()}
                className="gap-1.5"
              >
                {reviewMutation.isPending ? (
                  <>
                    <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                    <span>Signing off...</span>
                  </>
                ) : (
                  <>
                    <Send className="h-3.5 w-3.5" />
                    <span>Commit Sign-Off</span>
                  </>
                )}
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
