/**
 * frontend/src/lib/phase4-helpers.ts
 * Deterministic validation, sorting, and badge classification helpers for
 * Phase 4 Nurse Station and Hospital Administration portals.
 */
import type { NurseOrderItem, NurseVitalsCreateRequest } from "@/types/nurse";
import type { FefoBatchItem, SurgeTier } from "@/types/admin";

export const MAX_XRAY_UPLOAD_BYTES = 20 * 1024 * 1024; // 20 MB cap matching backend MAX_XRAY_FILE_BYTES
export const ALLOWED_XRAY_EXTENSIONS = new Set([".png", ".jpg", ".jpeg"]);

export interface VitalsValidationResult {
  valid: boolean;
  errors: string[];
}

/**
 * Validates 7-parameter RCP NEWS2 vitals bounds prior to submission,
 * matching backend NurseVitalsCreateRequest Pydantic constraints.
 */
export function validateVitalsBounds(input: NurseVitalsCreateRequest): VitalsValidationResult {
  const errors: string[] = [];

  if (!Number.isFinite(input.respiratory_rate) || input.respiratory_rate < 5 || input.respiratory_rate > 80) {
    errors.push("Respiratory rate must be between 5 and 80 breaths/min.");
  }
  if (!Number.isFinite(input.oxygen_saturation) || input.oxygen_saturation < 50 || input.oxygen_saturation > 100) {
    errors.push("Oxygen saturation (SpO2) must be between 50% and 100%.");
  }
  if (input.spo2_scale !== 1 && input.spo2_scale !== 2) {
    errors.push("SpO2 scale must be 1 (Standard) or 2 (Hypercapnic).");
  }
  if (!Number.isFinite(input.systolic_bp) || input.systolic_bp < 40 || input.systolic_bp > 300) {
    errors.push("Systolic BP must be between 40 and 300 mmHg.");
  }
  if (
    input.diastolic_bp !== undefined &&
    input.diastolic_bp !== null &&
    (!Number.isFinite(input.diastolic_bp) || input.diastolic_bp < 20 || input.diastolic_bp > 200)
  ) {
    errors.push("Diastolic BP must be between 20 and 200 mmHg.");
  }
  if (!Number.isFinite(input.heart_rate) || input.heart_rate < 20 || input.heart_rate > 300) {
    errors.push("Heart rate must be between 20 and 300 bpm.");
  }
  if (!["A", "C", "V", "P", "U"].includes(input.consciousness_level)) {
    errors.push("Consciousness (ACVPU) must be one of A, C, V, P, or U.");
  }
  if (!Number.isFinite(input.temperature) || input.temperature < 25 || input.temperature > 45) {
    errors.push("Temperature must be between 25.0 and 45.0 °C.");
  }

  return { valid: errors.length === 0, errors };
}

const ORDER_URGENCY_RANK: Record<string, number> = {
  STAT: 0,
  URGENT: 1,
  ROUTINE: 2,
};

/**
 * Sorts nurse physician orders strictly by clinical urgency (STAT -> URGENT -> ROUTINE),
 * then oldest creation timestamp first.
 */
export function sortNurseOrdersByUrgency(orders: NurseOrderItem[]): NurseOrderItem[] {
  return [...orders].sort((a, b) => {
    const rankA = ORDER_URGENCY_RANK[(a.urgency || "").toUpperCase()] ?? 9;
    const rankB = ORDER_URGENCY_RANK[(b.urgency || "").toUpperCase()] ?? 9;
    if (rankA !== rankB) return rankA - rankB;
    return (a.created_at || "").localeCompare(b.created_at || "");
  });
}

/**
 * Validates Chest X-Ray file extension and 20 MB size cap before upload.
 */
export function validateXrayUploadFile(fileName: string, sizeBytes: number): { valid: boolean; reason?: string } {
  const trimmed = (fileName || "").trim().toLowerCase();
  const dotIdx = trimmed.lastIndexOf(".");
  const ext = dotIdx >= 0 ? trimmed.slice(dotIdx) : "";
  if (!ALLOWED_XRAY_EXTENSIONS.has(ext)) {
    return { valid: false, reason: "Only PNG or JPEG Chest X-Ray images are supported." };
  }
  if (!Number.isFinite(sizeBytes) || sizeBytes <= 0) {
    return { valid: false, reason: "Selected X-Ray file is empty." };
  }
  if (sizeBytes > MAX_XRAY_UPLOAD_BYTES) {
    return { valid: false, reason: "Chest X-Ray file exceeds maximum allowed 20 MB limit." };
  }
  return { valid: true };
}

export interface SemanticBadgeStyle {
  label: string;
  classes: string;
}

/**
 * Maps FEFO pharmacy batch status into strict clinical color semantics.
 */
export function classifyFefoStatus(batch: Pick<FefoBatchItem, "fefo_status" | "days_to_expiry">): SemanticBadgeStyle {
  const status = (batch.fefo_status || "").toUpperCase();
  if (
    status.includes("CRITICAL") ||
    batch.days_to_expiry <= 30
  ) {
    return {
      label: status.replace(/_/g, " "),
      classes: "border-rose-300 bg-rose-50 text-rose-800",
    };
  }
  if (
    status.includes("WARNING") ||
    status.includes("NEAR_EXPIRY") ||
    batch.days_to_expiry <= 90
  ) {
    return {
      label: status.replace(/_/g, " "),
      classes: "border-amber-300 bg-amber-50 text-amber-800",
    };
  }
  return {
    label: "OPTIMAL FEFO",
    classes: "border-emerald-300 bg-emerald-50 text-emerald-800",
  };
}

/**
 * Maps ML-3 Outbreak Composite Surge Tier into strict clinical alert styles.
 */
export function classifySurgeTier(tier: SurgeTier | string): SemanticBadgeStyle {
  switch ((tier || "").toUpperCase()) {
    case "CRITICAL":
      return { label: "CRITICAL SURGE", classes: "border-rose-400 bg-rose-100 text-rose-900" };
    case "HIGH":
      return { label: "HIGH SURGE", classes: "border-orange-300 bg-orange-50 text-orange-800" };
    case "MODERATE":
      return { label: "MODERATE SURGE", classes: "border-amber-300 bg-amber-50 text-amber-800" };
    default:
      return { label: "LOW / STABLE", classes: "border-emerald-300 bg-emerald-50 text-emerald-800" };
  }
}
