"use client";

import React, { useState } from "react";
import {
  Cpu,
  Upload,
  Eye,
  AlertTriangle,
  ShieldAlert,
  CheckCircle2,
  RefreshCw,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  useAnalyzeMultiModalityImaging,
  type ImagingModalityType,
  type MultiModalityImagingResult,
} from "@/hooks/useDoctor";
import { UnavailableServiceNotice } from "@/components/clinical/UnavailableServiceNotice";

const MODALITY_OPTIONS: Array<{
  id: ImagingModalityType;
  label: string;
  subtitle: string;
  badge: string;
}> = [
  {
    id: "chest_xray",
    label: "Chest X-Ray (18 Pathologies)",
    subtitle: "Lung Mass, Nodule, Pneumothorax, Effusion, Cardiomegaly, Edema, Pneumonia",
    badge: "TorchXRayVision DenseNet121",
  },
  {
    id: "skin_cancer",
    label: "Skin Cancer Dermoscopy (7 ISIC)",
    subtitle: "Melanoma, Basal Cell Carcinoma, Actinic Keratoses, Benign Nevi",
    badge: "ViT-Base HAM10000",
  },
  {
    id: "brain_mri",
    label: "Brain Tumor MRI (4 Classes)",
    subtitle: "Glioma, Meningioma, Pituitary Tumor, No Tumor",
    badge: "Swin Neuro-Oncology",
  },
];

function urgencyBadgeClass(urgency: string): string {
  if (urgency === "EMERGENCY") return "bg-rose-600 text-white";
  if (urgency === "URGENT_ONCOLOGY_REFERRAL") return "bg-amber-600 text-white";
  if (urgency === "URGENT") return "bg-orange-500 text-white";
  return "bg-emerald-600 text-white";
}

export function MultiModalityImagingStudio() {
  const [modality, setModality] = useState<ImagingModalityType>("chest_xray");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [showHeatmap, setShowHeatmap] = useState(true);
  const [result, setResult] = useState<MultiModalityImagingResult | null>(null);

  const analyzeMutation = useAnalyzeMultiModalityImaging();

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] || null;
    setSelectedFile(file);
    setResult(null);
    if (file) {
      setPreviewUrl(URL.createObjectURL(file));
    } else {
      setPreviewUrl(null);
    }
  };

  const handleRunAnalysis = async () => {
    if (!selectedFile) return;
    try {
      const res = await analyzeMutation.mutateAsync({
        modality,
        file: selectedFile,
        generateHeatmap: true,
      });
      setResult(res);
    } catch {
      // Handled via analyzeMutation.error
    }
  };

  const is503 =
    analyzeMutation.isError &&
    ((analyzeMutation.error as any)?.status === 503 ||
      (analyzeMutation.error as any)?.message?.includes("503"));

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 border-b border-slate-100 pb-4">
        <div className="flex items-center space-x-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-100 text-sky-700">
            <Cpu className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="font-bold text-slate-900 text-lg">
                Multi-Modality Oncology &amp; Radiology AI Studio (DL-2)
              </h3>
              <span className="rounded-md bg-sky-100 px-2 py-0.5 text-xs font-semibold text-sky-800">
                GPU Offline Pretrained
              </span>
            </div>
            <p className="text-xs text-slate-500">
              Select imaging modality, upload scan (PNG/JPEG), and inspect possible findings, clinical urgency, and Grad-CAM / gradient saliency overlay.
            </p>
          </div>
        </div>
      </div>

      {/* Modality Selector */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        {MODALITY_OPTIONS.map((opt) => (
          <button
            key={opt.id}
            type="button"
            onClick={() => {
              setModality(opt.id);
              setResult(null);
            }}
            className={`text-left rounded-xl border p-3.5 transition ${
              modality === opt.id
                ? "border-sky-600 bg-sky-50/70 ring-1 ring-sky-600"
                : "border-slate-200 bg-white hover:bg-slate-50"
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <span className="font-bold text-xs text-slate-900">{opt.label}</span>
            </div>
            <p className="text-[11px] text-slate-500 mt-1">{opt.subtitle}</p>
            <span className="inline-block mt-2 rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-mono text-slate-600">
              {opt.badge}
            </span>
          </button>
        ))}
      </div>

      {/* File Upload + Action */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center gap-3 rounded-xl border border-dashed border-slate-300 bg-slate-50 p-4">
        <label className="flex-1 cursor-pointer">
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-700">
            <Upload className="h-4 w-4 text-sky-600" />
            <span>
              {selectedFile
                ? `Selected: ${selectedFile.name} (${(selectedFile.size / 1024).toFixed(1)} KB)`
                : "Choose PNG or JPEG medical scan (max 20 MB)"}
            </span>
          </div>
          <input
            type="file"
            accept="image/png,image/jpeg"
            onChange={handleFileChange}
            className="hidden"
          />
        </label>
        <Button
          type="button"
          size="sm"
          disabled={!selectedFile || analyzeMutation.isPending}
          onClick={handleRunAnalysis}
          className="gap-2 text-xs font-semibold"
        >
          {analyzeMutation.isPending ? (
            <>
              <RefreshCw className="h-4 w-4 animate-spin" />
              <span>Analyzing Scan...</span>
            </>
          ) : (
            <>
              <Eye className="h-4 w-4" />
              <span>Run AI Screening</span>
            </>
          )}
        </Button>
      </div>

      {/* Fail-closed 503 Notice */}
      {is503 && (
        <UnavailableServiceNotice
          serviceName="Multi-Modality Medical Imaging Engine (DL-2)"
          errorDetail={(analyzeMutation.error as any)?.message}
        />
      )}

      {analyzeMutation.isError && !is503 && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800 flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{(analyzeMutation.error as any)?.message || "Unable to analyze uploaded image."}</span>
        </div>
      )}

      {/* Results Panel */}
      {result && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 pt-2">
          {/* Left: Scan + Heatmap Viewer */}
          <div className="rounded-xl border border-slate-200 bg-slate-950 p-4 space-y-3">
            <div className="flex items-center justify-between text-xs text-slate-200">
              <span className="font-semibold">
                {showHeatmap && result.heatmap_base64 ? "AI Attention Overlay" : "Original Scan"}
              </span>
              {result.heatmap_base64 && (
                <button
                  type="button"
                  onClick={() => setShowHeatmap((v) => !v)}
                  className="rounded-md bg-slate-800 px-2.5 py-1 text-[11px] font-semibold text-sky-300 hover:bg-slate-700"
                >
                  {showHeatmap ? "Show Original" : "Show Heatmap"}
                </button>
              )}
            </div>
            <div className="flex items-center justify-center bg-black rounded-lg overflow-hidden min-h-[240px]">
              {showHeatmap && result.heatmap_base64 ? (
                <img
                  src={`data:image/png;base64,${result.heatmap_base64}`}
                  alt="AI Grad-CAM / Saliency Overlay"
                  className="max-h-72 object-contain"
                />
              ) : previewUrl ? (
                <img
                  src={previewUrl}
                  alt="Uploaded Medical Scan"
                  className="max-h-72 object-contain"
                />
              ) : null}
            </div>
            <p className="text-[11px] text-slate-400 font-mono">
              {result.heatmap_method || "Visual heatmap"} · Device: {result.device} · Source: {result.model_source}
            </p>
          </div>

          {/* Right: Structured Possible Findings & Urgency */}
          <div className="space-y-4">
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Primary Possible Finding
                </span>
                <span className={`rounded-md px-2 py-0.5 text-[11px] font-bold uppercase ${urgencyBadgeClass(result.urgency)}`}>
                  {result.urgency.replaceAll("_", " ")}
                </span>
              </div>
              <p className="text-base font-bold text-slate-900">{result.possible_primary_finding}</p>
              <p className="text-xs text-slate-700">{result.recommended_specialist_action}</p>
            </div>

            <div className="space-y-2">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-600">
                Ranked Possible Findings (Clinician-Only Scores)
              </h4>
              <div className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white">
                {result.possible_findings.slice(0, 6).map((f) => (
                  <div key={f.raw_label} className="flex items-center justify-between px-3 py-2 text-xs">
                    <div>
                      <span className="font-semibold text-slate-900">{f.finding}</span>
                      <span className="ml-2 rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-mono text-slate-600">
                        {f.category}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono font-bold text-slate-800">{f.score.toFixed(3)}</span>
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                          f.significance === "HIGH"
                            ? "bg-rose-100 text-rose-800"
                            : f.significance === "MODERATE"
                              ? "bg-amber-100 text-amber-800"
                              : "bg-slate-100 text-slate-600"
                        }`}
                      >
                        {f.significance}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-[11px] text-amber-900 flex items-start gap-2">
              {result.urgency === "EMERGENCY" ? (
                <ShieldAlert className="h-4 w-4 text-rose-600 shrink-0 mt-0.5" />
              ) : (
                <CheckCircle2 className="h-4 w-4 text-amber-700 shrink-0 mt-0.5" />
              )}
              <span>{result.clinical_disclaimer}</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
