"use client";

import React, { useState } from "react";
import {
  Layers,
  Sparkles,
  ShieldAlert,
  CheckCircle2,
  BookOpen,
  RefreshCw,
  AlertTriangle,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  useExpandedDifferential,
  useMultimodalClinicalFusion,
  type ExpandedDifferentialOutput,
  type MultimodalFusionResponse,
} from "@/hooks/useDoctor";
import { UnavailableServiceNotice } from "@/components/clinical/UnavailableServiceNotice";

interface MultimodalFusionStudioProps {
  initialSymptoms?: string[];
  latestVitals?: {
    respiratory_rate?: number | null;
    oxygen_saturation?: number | null;
    systolic_bp?: number | null;
    heart_rate?: number | null;
    consciousness_level?: string | null;
    temperature?: number | null;
  } | null;
}

export function MultimodalFusionStudio({
  initialSymptoms = [],
  latestVitals = null,
}: MultimodalFusionStudioProps) {
  const [symptomInput, setSymptomInput] = useState(
    initialSymptoms.length > 0 ? initialSymptoms.join(", ") : ""
  );
  const [includeVitals, setIncludeVitals] = useState(Boolean(latestVitals));
  const [includeRag, setIncludeRag] = useState(true);
  const [expandedRes, setExpandedRes] = useState<ExpandedDifferentialOutput | null>(null);
  const [fusionRes, setFusionRes] = useState<MultimodalFusionResponse | null>(null);

  const expandedMutation = useExpandedDifferential();
  const fusionMutation = useMultimodalClinicalFusion();

  const parsedSymptoms = symptomInput
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);

  const handleRunExpanded = async () => {
    if (parsedSymptoms.length === 0) return;
    try {
      const res = await expandedMutation.mutateAsync({
        symptoms: parsedSymptoms,
        top_k: 5,
      });
      setExpandedRes(res);
    } catch {
      // Handled via mutation error
    }
  };

  const handleRunFusion = async () => {
    const payload: Record<string, any> = {
      symptoms: parsedSymptoms,
      include_rag_guidelines: includeRag,
      top_k: 5,
    };

    if (includeVitals && latestVitals) {
      payload.vitals = {
        respiratory_rate: latestVitals.respiratory_rate ?? 16,
        oxygen_saturation: latestVitals.oxygen_saturation ?? 98,
        systolic_bp: latestVitals.systolic_bp ?? 120,
        heart_rate: latestVitals.heart_rate ?? 80,
        consciousness_level: latestVitals.consciousness_level || "A",
        temperature: latestVitals.temperature ?? 37.0,
      };
    }

    try {
      const res = await fusionMutation.mutateAsync(payload);
      setFusionRes(res);
    } catch {
      // Handled via mutation error
    }
  };

  const activeError = (fusionMutation.error || expandedMutation.error) as any;
  const is503 = activeError?.status === 503 || activeError?.message?.includes("503");

  return (
    <div className="space-y-6">
      {/* Header & Input Controls */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
        <div className="flex items-center space-x-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-100 text-violet-700">
            <Layers className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="font-bold text-slate-900 text-lg">
                209-Disease Differential &amp; Multimodal Clinical Fusion
              </h3>
              <span className="rounded-md bg-violet-100 px-2 py-0.5 text-xs font-semibold text-violet-800">
                DDXPlus + Columbia DBMI + NEWS2 + WHO RAG
              </span>
            </div>
            <p className="text-xs text-slate-500">
              Combines patient symptoms (English/Hinglish), RCP NEWS2 vitals, red-flag circuit breakers, and WHO/MedQuAD clinical guidelines into unified possible causes + urgency.
            </p>
          </div>
        </div>

        <div className="space-y-2">
          <label className="block text-xs font-bold uppercase tracking-wider text-slate-600">
            Patient Symptoms (comma-separated, English or Hinglish)
          </label>
          <input
            type="text"
            value={symptomInput}
            onChange={(e) => setSymptomInput(e.target.value)}
            placeholder="e.g., high fever, joint pain, headache, retro-orbital pain"
            className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm focus:border-violet-500 focus:outline-hidden"
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <div className="flex flex-wrap items-center gap-4 text-xs text-slate-700">
            <label className="flex items-center gap-1.5 cursor-pointer">
              <input
                type="checkbox"
                checked={includeVitals}
                disabled={!latestVitals}
                onChange={(e) => setIncludeVitals(e.target.checked)}
                className="rounded border-slate-300"
              />
              <span>
                Include Chart Vitals (NEWS2){!latestVitals ? " — none on chart" : ""}
              </span>
            </label>
            <label className="flex items-center gap-1.5 cursor-pointer">
              <input
                type="checkbox"
                checked={includeRag}
                onChange={(e) => setIncludeRag(e.target.checked)}
                className="rounded border-slate-300"
              />
              <span>Hydrate WHO + MedQuAD RAG Guidelines</span>
            </label>
          </div>

          <div className="flex items-center gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={parsedSymptoms.length === 0 || expandedMutation.isPending}
              onClick={handleRunExpanded}
              className="gap-1.5 text-xs font-semibold"
            >
              {expandedMutation.isPending ? (
                <RefreshCw className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Sparkles className="h-3.5 w-3.5 text-violet-600" />
              )}
              <span>209-Disease Differential</span>
            </Button>

            <Button
              type="button"
              size="sm"
              disabled={(parsedSymptoms.length === 0 && !includeVitals) || fusionMutation.isPending}
              onClick={handleRunFusion}
              className="gap-1.5 text-xs font-semibold bg-violet-600 hover:bg-violet-700 text-white"
            >
              {fusionMutation.isPending ? (
                <RefreshCw className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Layers className="h-3.5 w-3.5" />
              )}
              <span>Run Multimodal Fusion</span>
            </Button>
          </div>
        </div>
      </div>

      {is503 && (
        <UnavailableServiceNotice
          serviceName="Multimodal Clinical Fusion / Expanded Differential Engine"
          errorDetail={activeError?.message}
        />
      )}

      {activeError && !is503 && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800 flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{activeError?.message || "Assessment failed."}</span>
        </div>
      )}

      {/* Multimodal Fusion Output */}
      {fusionRes && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
            <div className="flex items-center gap-2">
              {fusionRes.emergency_circuit_breaker_triggered ? (
                <ShieldAlert className="h-5 w-5 text-rose-600" />
              ) : (
                <CheckCircle2 className="h-5 w-5 text-violet-600" />
              )}
              <h4 className="font-bold text-slate-900 text-sm">
                Unified Multimodal Assessment
              </h4>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {fusionRes.modalities_evaluated.map((m) => (
                <span
                  key={m}
                  className="rounded-md bg-slate-100 px-2 py-0.5 text-[10px] font-mono font-semibold text-slate-700"
                >
                  {m}
                </span>
              ))}
              <span
                className={`rounded-md px-2.5 py-0.5 text-xs font-bold uppercase ${
                  fusionRes.unified_urgency === "EMERGENCY"
                    ? "bg-rose-600 text-white"
                    : fusionRes.unified_urgency === "URGENT_ONCOLOGY_REFERRAL" ||
                        fusionRes.unified_urgency === "URGENT"
                      ? "bg-amber-600 text-white"
                      : "bg-emerald-600 text-white"
                }`}
              >
                {fusionRes.unified_urgency.replaceAll("_", " ")}
              </span>
            </div>
          </div>

          <p className="text-xs font-semibold text-slate-800 bg-slate-50 rounded-lg p-3 border border-slate-200">
            {fusionRes.recommended_clinical_action}
          </p>

          {fusionRes.cross_modal_clinical_notes.length > 0 && (
            <div className="space-y-1">
              <h5 className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
                Cross-Modal Clinical Notes
              </h5>
              <ul className="list-disc pl-5 text-xs text-slate-700 space-y-1">
                {fusionRes.cross_modal_clinical_notes.map((n, i) => (
                  <li key={i}>{n}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="space-y-2">
            <h5 className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Fused Possible Causes (Non-Diagnostic)
            </h5>
            <div className="divide-y divide-slate-100 rounded-xl border border-slate-200">
              {fusionRes.fused_possible_causes.map((c, i) => (
                <div key={i} className="p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
                  <div>
                    <span className="font-bold text-slate-900">{c.possible_cause}</span>
                    <span className="ml-2 font-mono text-[10px] bg-sky-50 text-sky-800 px-1.5 py-0.5 rounded border border-sky-200">
                      ICD-10: {c.icd10_code}
                    </span>
                    <span className="ml-2 text-[10px] font-bold px-1.5 py-0.5 rounded bg-violet-100 text-violet-800">
                      {c.concordance.replaceAll("_", " ")}
                    </span>
                    <p className="text-[11px] text-slate-500 mt-1">{c.evidence_summary}</p>
                  </div>
                  <span className="font-mono font-bold text-slate-700 shrink-0">
                    Score: {c.clinician_fusion_score.toFixed(3)}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {fusionRes.rag_guidelines.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                <BookOpen className="h-3.5 w-3.5 text-emerald-600" />
                <span>WHO &amp; MedQuAD Clinical Guidelines</span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                {fusionRes.rag_guidelines.map((g, idx) => (
                  <div key={idx} className="rounded-xl border border-emerald-100 bg-emerald-50/40 p-3 text-xs space-y-1">
                    <div className="flex items-center justify-between gap-1">
                      <span className="font-bold text-emerald-900 truncate">{g.focus}</span>
                      <span className="text-[10px] font-mono bg-emerald-100 text-emerald-800 px-1.5 py-0.5 rounded">
                        {g.source}
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-600 line-clamp-3">{g.excerpt}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          <p className="text-[11px] text-slate-500 italic">{fusionRes.clinical_disclaimer}</p>
        </div>
      )}

      {/* 209-Disease Expanded Differential Output */}
      {expandedRes && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3">
          <div className="flex items-center justify-between border-b border-slate-100 pb-2">
            <h4 className="font-bold text-sm text-slate-900">
              Expanded Differential ({expandedRes.catalog_disease_count} Diseases Indexed)
            </h4>
            <span className="text-[11px] text-slate-500">
              Matched tokens: {expandedRes.normalized_input_symptoms.join(", ") || "none"}
            </span>
          </div>
          <div className="divide-y divide-slate-100 rounded-xl border border-slate-200">
            {expandedRes.possible_causes.map((c, idx) => (
              <div key={idx} className="p-3 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="font-bold text-slate-900">{c.disease_name}</span>
                    <span className="ml-2 font-mono text-[10px] bg-slate-100 text-slate-700 px-1.5 py-0.5 rounded">
                      ICD-10: {c.icd10_code}
                    </span>
                  </div>
                  <span className="font-bold text-[10px] uppercase px-2 py-0.5 rounded bg-amber-100 text-amber-900">
                    {c.urgency_tier}
                  </span>
                </div>
                {c.discriminating_followup_symptoms.length > 0 && (
                  <p className="text-[11px] text-sky-700">
                    Ask follow-up: {c.discriminating_followup_symptoms.slice(0, 3).join(", ")}
                  </p>
                )}
              </div>
            ))}
          </div>
          <p className="text-[11px] text-slate-500 italic">{expandedRes.clinical_disclaimer}</p>
        </div>
      )}
    </div>
  );
}
