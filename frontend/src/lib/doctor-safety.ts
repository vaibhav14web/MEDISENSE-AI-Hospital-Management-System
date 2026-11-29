// ============================================================================
// MediSense (AI-HMS) — Phase 3 Doctor Dashboard Safety & Clinical Helpers
// File: frontend/src/lib/doctor-safety.ts
//
// Authoritative clinical and security invariants:
// 1. Break-Glass Justification Validation (Entropy >= 2.5, Length >= 15, Chars >= 6)
// 2. TreeSHAP Δ Log-Odds Math & Specificity Warning Logic (< 2 symptoms)
// 3. 6-Stage Fail-Closed Prescription Safety & Override Evaluation (>= 20 chars)
// 4. Grad-CAM Opacity Clamping (0-100) & Safe Overlay Formatting
// 5. CPOE Order Catalog Validation & Order Discontinuation (>= 10 chars)
// ============================================================================

import {
  DoctorQueuePatient,
  ORDER_CODE_CATALOG,
  OrderType,
  SafetyAlert,
  RxSafetyValidationResult,
  SymptomShapContribution,
} from "@/types/doctor";

// ----------------------------------------------------------------------------
// 1. Break-Glass Justification & Shannon Entropy Security Validator
// Matches backend backend/app/auth/dependencies.py:validate_break_glass_justification
// ----------------------------------------------------------------------------

export const FORBIDDEN_BREAK_GLASS_BOILERPLATES = [
  "test test test",
  "break glass break glass",
  "justification justification",
  "emergency emergency",
  "emergency access required immediately",
  "emergency access required",
  "emergency access",
  "asdf",
  "qwerty",
  "placeholder justification",
];

/**
 * Computes Shannon entropy H(X) in bits per character:
 * H(X) = -sum(p_i * log2(p_i))
 */
export function calculateShannonEntropy(str: string): number {
  if (!str || str.length === 0) return 0;

  const frequencies: Record<string, number> = {};
  for (const char of str) {
    frequencies[char] = (frequencies[char] || 0) + 1;
  }

  const length = str.length;
  let entropy = 0;

  for (const char in frequencies) {
    const p = frequencies[char] / length;
    entropy -= p * Math.log2(p);
  }

  return entropy;
}

export interface BreakGlassValidationResult {
  isValid: boolean;
  errorCode?: string;
  errorMessage?: string;
  entropy?: number;
}

/**
 * Validates clinical break-glass justification against strict backend criteria:
 * - Length >= 15 characters
 * - Distinct characters >= 6
 * - Shannon entropy >= 2.5 bits/character
 * - Word tokens >= 2 (length >= 2 each)
 * - Distinct words >= 2 and non-repetitive
 * - No meaningless boilerplate sequences
 */
export function validateBreakGlassJustification(
  justification: string | null | undefined
): BreakGlassValidationResult {
  if (!justification || justification.trim().length === 0) {
    return {
      isValid: false,
      errorCode: "EMPTY_JUSTIFICATION",
      errorMessage: "Access outside assigned care scope requires a clinical justification.",
    };
  }

  const cleaned = justification.trim();

  // Length check (minimum 15 characters)
  if (cleaned.length < 15) {
    return {
      isValid: false,
      errorCode: "JUSTIFICATION_TOO_SHORT_MIN_15_CHARS",
      errorMessage: `Clinical justification must be at least 15 characters (currently ${cleaned.length}).`,
    };
  }

  // Normalized string for character diversity & entropy (lowercase, without spaces)
  const normalizedNoSpaces = cleaned.toLowerCase().replace(/\s+/g, "");

  // Character diversity (minimum 6 unique characters)
  const uniqueChars = new Set(normalizedNoSpaces.split(""));
  if (uniqueChars.size < 6) {
    return {
      isValid: false,
      errorCode: "INSUFFICIENT_CHARACTER_DIVERSITY",
      errorMessage: "Justification lacks character diversity (at least 6 unique characters required).",
    };
  }

  // Shannon entropy (minimum 2.5 bits/char)
  const entropy = calculateShannonEntropy(normalizedNoSpaces);
  if (entropy < 2.5) {
    return {
      isValid: false,
      errorCode: "INSUFFICIENT_SHANNON_ENTROPY",
      errorMessage: `Justification entropy (${entropy.toFixed(2)} bits/char) is too low (minimum 2.5 required). Avoid repetitive sequences.`,
      entropy,
    };
  }

  // Word tokens check
  const words = cleaned
    .toLowerCase()
    .split(/[\s,.;:!?\-+]+/)
    .filter((w) => w.length >= 2);

  if (words.length < 2) {
    return {
      isValid: false,
      errorCode: "INSUFFICIENT_WORD_COUNT",
      errorMessage: "Justification must contain at least 2 distinct clinical words.",
      entropy,
    };
  }

  const uniqueWords = new Set(words);
  if (uniqueWords.size < 2 || (words.length >= 4 && uniqueWords.size < 3)) {
    return {
      isValid: false,
      errorCode: "REPETITIVE_WORD_TOKENS",
      errorMessage: "Justification contains overly repetitive word patterns.",
      entropy,
    };
  }

  // Forbidden boilerplate check
  const lower = cleaned.toLowerCase();
  for (const phrase of FORBIDDEN_BREAK_GLASS_BOILERPLATES) {
    if (lower.includes(phrase)) {
      return {
        isValid: false,
        errorCode: "MEANINGLESS_PLACEHOLDER_JUSTIFICATION",
        errorMessage: "Standardized placeholder or boilerplate text is forbidden. Provide a patient-specific clinical justification.",
        entropy,
      };
    }
  }

  return {
    isValid: true,
    entropy,
  };
}

// ----------------------------------------------------------------------------
// 2. TreeSHAP Δ Log-Odds Math & Specificity Warning Logic
// ----------------------------------------------------------------------------

export const MIN_SPECIFIC_SYMPTOM_COUNT = 2;
export const LOW_SPECIFICITY_WARNING_MESSAGE =
  "Insufficient symptom specificity (fewer than 2 distinct clinical symptoms matched). Top candidates represent non-diagnostic statistical associations from a narrow symptom set; collect additional symptom duration, severity, and associated signs before clinical interpretation.";

/**
 * Returns true if symptom context is insufficient (< 2 distinct symptoms)
 */
export function isInsufficientSymptomContext(symptoms: string[] | undefined | null): boolean {
  if (!symptoms || !Array.isArray(symptoms)) return true;
  const uniqueSymptoms = new Set(symptoms.map((s) => s.trim().toLowerCase()).filter(Boolean));
  return uniqueSymptoms.size < MIN_SPECIFIC_SYMPTOM_COUNT;
}

/**
 * Formats TreeSHAP Δ log-odds with explicit +/- prefix and 2 decimal places:
 * e.g. +2.45 or -1.18
 */
export function formatDeltaLogOdds(delta: number): string {
  if (isNaN(delta)) return "0.00";
  const prefix = delta >= 0 ? "+" : "";
  return `${prefix}${delta.toFixed(2)}`;
}

/**
 * Reconstructs the predicted logit from base expected log-odds + sum of active contributions:
 * logit = base_expected_log_odds + sum(shap_log_odds_contributions)
 */
export function computePredictedLogit(
  baseExpectedLogOdds: number,
  contributions: SymptomShapContribution[]
): number {
  const sumDelta = contributions.reduce((acc, c) => acc + (c.delta_log_odds || 0), 0);
  return Number((baseExpectedLogOdds + sumDelta).toFixed(4));
}

// ----------------------------------------------------------------------------
// 3. 6-Stage Medication Safety Gate & Override Invariants
// ----------------------------------------------------------------------------

/**
 * Checks if any alert is a fatal hard contraindication (cannot be overridden by prescriber)
 */
export function isHardContraindication(alert: SafetyAlert | null | undefined): boolean {
  if (!alert) return false;
  return (
    alert.severity === "contraindicated" &&
    alert.alert_type !== "FORMULARY_UNMAPPED" // Formulary unmapped is handled via Stage 1 422
  );
}

/**
 * Checks if the draft prescription contains any hard block preventing commit
 */
export function hasHardContraindications(alerts: SafetyAlert[] | null | undefined): boolean {
  if (!alerts || !Array.isArray(alerts)) return false;
  return alerts.some((a) => isHardContraindication(a));
}

/**
 * Checks if any alert requires a clinical override reason
 */
export function hasSoftBlockingAlerts(alerts: SafetyAlert[] | null | undefined): boolean {
  if (!alerts || !Array.isArray(alerts)) return false;
  return alerts.some(
    (a) =>
      Boolean(a) &&
      a.blocks_commit &&
      (a.severity === "mild" || a.severity === "moderate" || a.severity === "severe")
  );
}

/**
 * Validates clinical override reason (minimum 20 characters required per Stage 6)
 */
export function isValidOverrideReason(reason: string | null | undefined): boolean {
  if (!reason) return false;
  return reason.trim().length >= 20;
}

/**
 * Determines whether prescription commit can proceed based on safety gate result and override reason.
 * Strictly adheres to fail-closed clinical safety invariants:
 * - Unperformed, null, or undefined validation results strictly fail closed (canCommit: false).
 * - Stage 1 Formulary Lock strictly blocks commit (canCommit: false).
 * - Hard contraindications strictly block commit (cannot be overridden by any rationale).
 * - Soft blocking warnings require a valid clinical override reason (>= 20 characters).
 * - General commit blocks (result.is_commit_blocked = true) that cannot be overridden strictly block commit.
 */
export function canCommitPrescription(
  result: RxSafetyValidationResult | null | undefined,
  overrideReason?: string | null
): { canCommit: boolean; reason?: string } {
  // Fail-closed invariant: If validation has not been performed, is null, or undefined, strictly fail closed.
  if (!result) {
    return {
      canCommit: false,
      reason: "Prescription safety validation has not been performed or evaluated.",
    };
  }

  // Stage 1: Formulary Lock (HTTP 422)
  if (result.has_unmapped_formulary_lock) {
    return {
      canCommit: false,
      reason: "Formulary Lock: Unmapped medication in prescription draft (HTTP 422).",
    };
  }

  const alerts = result.alerts || [];

  // Hard Contraindications (non-overridable by any justification)
  if (hasHardContraindications(alerts)) {
    return {
      canCommit: false,
      reason: "Hard Contraindication: Prescription contains absolute contraindications that cannot be overridden.",
    };
  }

  // Soft Warnings (require >= 20 chars override)
  if (result.requires_override || hasSoftBlockingAlerts(alerts)) {
    if (!isValidOverrideReason(overrideReason)) {
      return {
        canCommit: false,
        reason: "Override Required: Clinical justification of at least 20 characters is required for blocking safety alerts.",
      };
    }
  }

  // General fail-closed gate: If commit is blocked and cannot be satisfied via override
  if (result.is_commit_blocked && !result.requires_override && !hasSoftBlockingAlerts(alerts)) {
    return {
      canCommit: false,
      reason: "Prescription commit is blocked by clinical safety gate.",
    };
  }

  return { canCommit: true };
}

// ----------------------------------------------------------------------------
// 4. DenseNet-121 Grad-CAM Opacity Clamping
// ----------------------------------------------------------------------------

/**
 * Clamps slider opacity percentage strictly between 0 and 100
 */
export function clampGradCamOpacity(val: number): number {
  if (isNaN(val)) return 50;
  return Math.max(0, Math.min(100, Math.round(val)));
}

/**
 * Converts 0-100 opacity slider value to CSS opacity 0.0 - 1.0
 */
export function opacityToCssValue(opacityPercent: number): number {
  return Number((clampGradCamOpacity(opacityPercent) / 100).toFixed(2));
}

/**
 * Formats safe proxy URL for Grad-CAM overlay image, strictly avoiding server filesystem leak
 */
export function formatSafeGradCamUrl(imageId: string): string {
  const cleanId = imageId.trim().replace(/[\/\\]/g, "").replace(/\.+/g, "");
  const sanitizedId = encodeURIComponent(cleanId);
  return `/api/v1/ai/dl/gradcam-image/${sanitizedId}`;
}

// ----------------------------------------------------------------------------
// 5. CPOE Physician Order Catalog Validation
// ----------------------------------------------------------------------------

/**
 * Validates that an order code belongs to the specified order type catalog
 */
export function isValidOrderCode(orderType: OrderType, orderCode: string): boolean {
  if (!orderType || !orderCode) return false;
  const list = ORDER_CODE_CATALOG[orderType];
  if (!list) return false;
  return list.some((item) => item.code.toUpperCase() === orderCode.trim().toUpperCase());
}

/**
 * Validates discontinuation reason length (minimum 10 characters)
 */
export function isValidDiscontinueReason(reason: string | null | undefined): boolean {
  if (!reason) return false;
  return reason.trim().length >= 10;
}

// ----------------------------------------------------------------------------
// 6. Doctor Queue NEWS2 Acuity Sorting & Casualty Prioritization
// ----------------------------------------------------------------------------

/**
 * Checks if a queue patient represents an Emergency Casualty case
 */
export function isEmergencyCasualtyPatient(patient: DoctorQueuePatient): boolean {
  if (!patient) return false;
  const status = patient.status?.toLowerCase();
  return (
    patient.risk_band === "EMERGENCY" ||
    status === "casualty" ||
    status === "emergency"
  );
}

/**
 * Computes deterministic acuity rank (4 = Emergency Casualty, 3 = High, 2 = Medium, 1 = Low)
 */
export function getPatientAcuityRank(patient: DoctorQueuePatient): number {
  if (isEmergencyCasualtyPatient(patient)) return 4;
  if (patient.risk_band === "HIGH" || (patient.news2_score !== undefined && patient.news2_score >= 7)) {
    return 3;
  }
  if (
    patient.risk_band === "MEDIUM" ||
    patient.risk_band === "LOW_MEDIUM" ||
    (patient.news2_score !== undefined && patient.news2_score >= 3)
  ) {
    return 2;
  }
  return 1;
}

/**
 * Sorts doctor queue patients by NEWS2 acuity descending:
 * 1. Emergency Casualty pinned to top (Rank 4)
 * 2. High Acuity / Critical NEWS2 >= 7 (Rank 3)
 * 3. Medium Acuity (Rank 2)
 * 4. Low Acuity (Rank 1)
 * Secondary sort: NEWS2 score descending, then alphabetical by full_name.
 */
export function sortDoctorQueuePatients(patients: DoctorQueuePatient[]): DoctorQueuePatient[] {
  return [...patients].sort((a, b) => {
    const rankA = getPatientAcuityRank(a);
    const rankB = getPatientAcuityRank(b);
    if (rankB !== rankA) {
      return rankB - rankA;
    }

    const scoreA = a.news2_score ?? -1;
    const scoreB = b.news2_score ?? -1;
    if (scoreB !== scoreA) {
      return scoreB - scoreA;
    }

    return a.full_name.localeCompare(b.full_name);
  });
}

// ----------------------------------------------------------------------------
// 7. Hinglish Clinical Vocabulary Normalization Mapping
// Matches backend backend/app/ai/symptom_vocab.py:RAW_SYNONYM_ROWS
// ----------------------------------------------------------------------------

export const HINGLISH_SYMPTOM_MAP: Record<string, string> = {
  "sir dard": "headache",
  "sar dard": "headache",
  "sardard": "headache",
  "sirdard": "headache",
  "matha dard": "headache",
  "tez bukhar": "high_fever",
  "bukhar": "high_fever",
  "bukhaar": "high_fever",
  "halka bukhar": "mild_fever",
  "pet dard": "abdominal_pain",
  "pet me dard": "abdominal_pain",
  "ulti": "vomiting",
  "ulti aana": "vomiting",
  "ji machlana": "nausea",
  "jee machlana": "nausea",
  "matli": "nausea",
  "chakkar": "dizziness",
  "chakkar aana": "dizziness",
  "khansi": "cough",
  "sukhi khansi": "cough",
  "badan dard": "muscle_pain",
  "thakan": "fatigue",
  "kamzori": "fatigue",
  "saans phoolna": "breathlessness",
  "saans lene me takleef": "breathlessness",
  "dast": "diarrhoea",
  "loose motions": "diarrhoea",
  "chhati me dard": "chest_pain",
  "khujli": "itching",
  "peeli aankhein": "yellowing_of_eyes",
  "peela peshab": "yellow_urine",
  "gale me kharash": "throat_irritation",
  "thand lagna": "chills",
  "kapkapi": "shivering",
  "jodon me dard": "joint_pain",
};

export interface ResolvedSymptom {
  original: string;
  normalized: string;
  resolvedCatalogFeature: string;
  isHinglish: boolean;
}

/**
 * Resolves a raw symptom input against the Hinglish synonym table and normalizes to snake_case
 */
export function resolveHinglishSymptom(input: string): ResolvedSymptom {
  const trimmed = input.trim();
  const normalized = trimmed.toLowerCase();
  if (HINGLISH_SYMPTOM_MAP[normalized]) {
    return {
      original: trimmed,
      normalized,
      resolvedCatalogFeature: HINGLISH_SYMPTOM_MAP[normalized],
      isHinglish: true,
    };
  }
  return {
    original: trimmed,
    normalized,
    resolvedCatalogFeature: normalized.replace(/[\s-]+/g, "_"),
    isHinglish: false,
  };
}
