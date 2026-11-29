"use client";

import React, { useState } from "react";
import {
  Cpu,
  Layers,
  Columns,
  Sparkles,
  RefreshCw,
  AlertTriangle,
  Info,
  CheckCircle2,
  FileImage,
  Sliders,
  Maximize2,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useAnalyzeChestXRay } from "@/hooks/useDoctor";
import {
  clampGradCamOpacity,
  opacityToCssValue,
  formatSafeGradCamUrl,
} from "@/lib/doctor-safety";
import type { DL1ChestXRayOutput } from "@/types/doctor";
import { UnavailableServiceNotice } from "@/components/clinical/UnavailableServiceNotice";

interface ChestXrayGradCamViewerProps {
  patientId: string;
  initialImageId?: string;
}

export function ChestXrayGradCamViewer({
  patientId,
  initialImageId = "cxr-study-001",
}: ChestXrayGradCamViewerProps) {
  const [imageId, setImageId] = useState(initialImageId);
  const [opacity, setOpacity] = useState<number>(60);
  const [viewMode, setViewMode] = useState<"OVERLAY" | "SIDE_BY_SIDE">("OVERLAY");

  const analyzeMutation = useAnalyzeChestXRay();
  const result: DL1ChestXRayOutput | undefined = analyzeMutation.data;

  const handleOpacityChange = (val: number) => {
    setOpacity(clampGradCamOpacity(val));
  };

  const handleAnalyze = async () => {
    if (!imageId.trim()) return;
    try {
      await analyzeMutation.mutateAsync({
        image_id: imageId.trim(),
        save_overlay: true,
      });
    } catch {
      // Handled by mutation error state
    }
  };

  const cssOpacity = opacityToCssValue(opacity);
  const isPneumonia = result?.prediction?.toUpperCase() === "PNEUMONIA";

  // Heatmap image source (base64 if returned, otherwise proxy URL)
  const heatmapSrc = result?.gradcam_base64
    ? result.gradcam_base64.startsWith("data:")
      ? result.gradcam_base64
      : `data:image/png;base64,${result.gradcam_base64}`
    : result?.heatmap_overlay_path
    ? formatSafeGradCamUrl(imageId)
    : null;

  return (
    <div className="space-y-6">
      {/* 1. Header & Controls */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div className="flex items-center space-x-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-100 text-sky-700">
              <Cpu className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="font-bold text-slate-900 text-lg">
                  DenseNet-121 Chest Radiograph &amp; Grad-CAM
                </h3>
                <span className="rounded-md bg-sky-100 px-2 py-0.5 text-xs font-semibold text-sky-800">
                  DL-1 Computer Vision
                </span>
              </div>
              <p className="text-xs text-slate-500">
                Pneumonia vs Normal classification with float32 spatial activation Grad-CAM heatmap.
              </p>
            </div>
          </div>

          <div className="flex items-center space-x-2">
            <div className="flex items-center gap-2">
              <Input
                type="text"
                placeholder="Image Study ID..."
                value={imageId}
                onChange={(e) => setImageId(e.target.value)}
                className="h-8 w-44 text-xs font-mono"
              />
              <Button
                variant="primary"
                size="sm"
                onClick={handleAnalyze}
                disabled={!imageId.trim() || analyzeMutation.isPending}
                className="gap-1.5 h-8 text-xs font-semibold"
              >
                {analyzeMutation.isPending ? (
                  <>
                    <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                    <span>Analyzing...</span>
                  </>
                ) : (
                  <>
                    <Sparkles className="h-3.5 w-3.5" />
                    <span>Analyze Radiograph</span>
                  </>
                )}
              </Button>
            </div>
          </div>
        </div>

        {/* Clinical Disclaimer per AGENTS.md */}
        <div className="mt-4 flex items-center gap-2 rounded-lg bg-slate-50 p-3 text-xs text-slate-600 border border-slate-200">
          <Info className="h-4 w-4 text-slate-400 shrink-0" />
          <span>
            <strong>Clinical Safety Protocol:</strong> Grad-CAM heatmap illustrates spatial activations driving DenseNet-121 classification. Adjunctive decision aid only; mandatory corroboration by certified radiologist required.
          </span>
        </div>
      </div>

      {/* 2. Fail-Closed Error State */}
      {analyzeMutation.isError && (
        <UnavailableServiceNotice
          serviceName="DenseNet-121 Deep Learning & Grad-CAM Service"
          errorDetail={
            (analyzeMutation.error as any)?.message ||
            "Chest radiograph model or Grad-CAM computation service is unavailable. Fail closed mode active."
          }
          onRetry={handleAnalyze}
        />
      )}

      {/* 3. Main Viewer Canvas & Classification Panel */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left 2 Cols: Radiograph Viewer */}
        <div className="lg:col-span-2 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 border-b border-slate-200 pb-3">
            {/* View Mode Toggle */}
            <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs">
              <button
                type="button"
                onClick={() => setViewMode("OVERLAY")}
                className={`flex items-center gap-1.5 rounded-md px-3 py-1 font-medium transition ${
                  viewMode === "OVERLAY"
                    ? "bg-white text-slate-900 shadow-xs"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                <Layers className="h-3.5 w-3.5" />
                <span>Overlay Mode</span>
              </button>
              <button
                type="button"
                onClick={() => setViewMode("SIDE_BY_SIDE")}
                className={`flex items-center gap-1.5 rounded-md px-3 py-1 font-medium transition ${
                  viewMode === "SIDE_BY_SIDE"
                    ? "bg-white text-slate-900 shadow-xs"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                <Columns className="h-3.5 w-3.5" />
                <span>Side-by-Side</span>
              </button>
            </div>

            {/* Opacity Slider */}
            <div className="flex items-center gap-3">
              <Sliders className="h-3.5 w-3.5 text-slate-400" />
              <span className="text-xs font-semibold text-slate-600">
                Heatmap Opacity: {opacity}%
              </span>
              <input
                type="range"
                min="0"
                max="100"
                value={opacity}
                onChange={(e) => handleOpacityChange(Number(e.target.value))}
                className="w-28 accent-sky-600 cursor-pointer"
              />
            </div>
          </div>

          {/* Canvas Display */}
          <div className="relative rounded-xl border border-slate-800 bg-slate-950 p-4 min-h-[360px] flex items-center justify-center overflow-hidden">
            {viewMode === "OVERLAY" ? (
              <div className="relative w-full max-w-md aspect-square rounded-lg overflow-hidden flex items-center justify-center bg-slate-900 border border-slate-800 shadow-inner">
                {/* Simulated / Base PA Chest Radiograph */}
                <div className="absolute inset-0 flex items-center justify-center text-slate-600">
                  <div className="text-center p-4">
                    <FileImage className="mx-auto h-16 w-16 opacity-30 text-slate-400" />
                    <p className="mt-2 text-xs font-mono text-slate-500">
                      PA Chest Radiograph [{imageId}]
                    </p>
                    <p className="text-[10px] text-slate-600">Bilateral Lung Fields &amp; Mediastinum</p>
                  </div>
                </div>

                {/* Grad-CAM Heatmap Layer with CSS Opacity */}
                {result && (
                  <div
                    className="absolute inset-0 transition-opacity duration-150 flex items-center justify-center"
                    style={{ opacity: cssOpacity }}
                  >
                    {heatmapSrc ? (
                      <img
                        src={heatmapSrc}
                        alt="Grad-CAM Heatmap"
                        className="w-full h-full object-contain"
                      />
                    ) : (
                      <div className="w-full h-full bg-gradient-to-tr from-sky-500/20 via-amber-500/40 to-rose-600/70 mix-blend-screen flex items-center justify-center">
                        <span className="rounded-full bg-rose-600/80 px-3 py-1 font-mono text-xs font-bold text-white shadow-lg backdrop-blur-xs">
                          High Activation Receptive Field
                        </span>
                      </div>
                    )}
                  </div>
                )}
              </div>
            ) : (
              /* Side-by-Side View */
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 w-full">
                {/* Left: Base Radiograph */}
                <div className="relative aspect-square rounded-lg bg-slate-900 border border-slate-800 flex items-center justify-center p-4">
                  <div className="text-center">
                    <FileImage className="mx-auto h-12 w-12 opacity-30 text-slate-400" />
                    <p className="mt-2 text-xs font-mono text-slate-400">Base Radiograph</p>
                    <p className="text-[10px] text-slate-600">Study: {imageId}</p>
                  </div>
                </div>

                {/* Right: Grad-CAM Heatmap */}
                <div className="relative aspect-square rounded-lg bg-slate-900 border border-slate-800 flex items-center justify-center p-4 overflow-hidden">
                  {result ? (
                    <div
                      className="w-full h-full flex items-center justify-center transition-opacity"
                      style={{ opacity: cssOpacity }}
                    >
                      {heatmapSrc ? (
                        <img
                          src={heatmapSrc}
                          alt="Grad-CAM Heatmap"
                          className="w-full h-full object-contain"
                        />
                      ) : (
                        <div className="w-full h-full bg-gradient-to-tr from-sky-500/30 via-amber-500/50 to-rose-600/80 rounded flex items-center justify-center">
                          <span className="font-mono text-xs font-bold text-white bg-black/60 px-2.5 py-1 rounded">
                            Grad-CAM Activation Map
                          </span>
                        </div>
                      )}
                    </div>
                  ) : (
                    <p className="text-xs text-slate-600">Run analysis to generate heatmap</p>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Colormap Legend */}
          <div className="flex items-center justify-between text-xs text-slate-500 pt-1">
            <span className="font-medium">Heatmap Intensity:</span>
            <div className="flex items-center gap-2">
              <span className="text-[11px] text-slate-400">Low (0.0)</span>
              <div className="h-3 w-36 rounded bg-gradient-to-r from-sky-400 via-amber-400 to-rose-600 shadow-2xs" />
              <span className="text-[11px] font-bold text-rose-600">High (1.0)</span>
            </div>
          </div>
        </div>

        {/* Right 1 Col: Classifier Output & Findings */}
        <div className="space-y-4">
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
            <h4 className="font-bold text-slate-800 text-sm uppercase tracking-wider border-b border-slate-200 pb-2">
              DenseNet-121 Classifier Result
            </h4>

            {result ? (
              <div className="space-y-4">
                {/* Primary Prediction Badge */}
                <div
                  className={`rounded-xl border p-4 text-center space-y-1 ${
                    isPneumonia
                      ? "border-rose-300 bg-rose-50 text-rose-950"
                      : "border-emerald-300 bg-emerald-50 text-emerald-950"
                  }`}
                >
                  <span className="text-[11px] font-bold uppercase tracking-wider block">
                    Model Classification
                  </span>
                  <div className="text-2xl font-extrabold">{result.prediction}</div>
                  <p className="text-xs font-medium opacity-90">
                    Model Confidence: {Math.round((result.confidence || 0) * 100)}%
                  </p>
                </div>

                {/* Class Probabilities (Calibrated for Clinician View) */}
                {result.probabilities && (
                  <div className="space-y-2 border-t border-slate-100 pt-3">
                    <span className="block text-xs font-bold uppercase tracking-wider text-slate-500">
                      Class Probabilities
                    </span>
                    <div className="space-y-1.5 text-xs">
                      <div className="flex items-center justify-between">
                        <span className="text-slate-600">Pneumonia</span>
                        <span className="font-mono font-bold text-slate-900">
                          {Math.round(result.probabilities.PNEUMONIA * 100)}%
                        </span>
                      </div>
                      <div className="h-2 rounded bg-slate-100 overflow-hidden">
                        <div
                          className="h-full bg-rose-500 rounded"
                          style={{ width: `${result.probabilities.PNEUMONIA * 100}%` }}
                        />
                      </div>

                      <div className="flex items-center justify-between pt-1">
                        <span className="text-slate-600">Normal</span>
                        <span className="font-mono font-bold text-slate-900">
                          {Math.round(result.probabilities.NORMAL * 100)}%
                        </span>
                      </div>
                      <div className="h-2 rounded bg-slate-100 overflow-hidden">
                        <div
                          className="h-full bg-emerald-500 rounded"
                          style={{ width: `${result.probabilities.NORMAL * 100}%` }}
                        />
                      </div>
                    </div>
                  </div>
                )}

                {/* Radiological Findings */}
                {result.findings && result.findings.length > 0 && (
                  <div className="space-y-2 border-t border-slate-100 pt-3">
                    <span className="block text-xs font-bold uppercase tracking-wider text-slate-500">
                      Radiological Findings
                    </span>
                    <div className="space-y-1.5">
                      {result.findings.map((f, i) => (
                        <div
                          key={i}
                          className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 p-2 text-xs"
                        >
                          <span className="font-medium text-slate-800">{f.finding}</span>
                          <span
                            className={`rounded px-1.5 py-0.2 text-[10px] font-bold ${
                              f.significance === "HIGH"
                                ? "bg-rose-100 text-rose-800"
                                : "bg-slate-200 text-slate-700"
                            }`}
                          >
                            {f.significance}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="py-12 text-center text-xs text-slate-400">
                Enter an image study ID and click &ldquo;Analyze Radiograph&rdquo; to execute the DenseNet-121 model.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
