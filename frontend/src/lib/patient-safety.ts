// ============================================================================
// MediSense (AI-HMS) — Phase 2 Patient Portal Safety & Utility Helpers
// File: frontend/src/lib/patient-safety.ts
//
// Governed by c:\AI_HMS\AGENTS.md:
// - Zero Probabilities Invariant (CLIN-002)
// - Emergency Circuit-Breaker Lockout
// - Fail-Closed HTTP 503 Handling
// - 90-Day Booking Horizon & UUID v4 Idempotency
// ============================================================================

import { ApiError } from "@/types/auth";

// Regex definitions matching backend percentage_leakage_validator.py
export const PROHIBITED_CERTAINTY_TERMS =
  /\b(probability|probabilities|confidence|likelihood|chance|chances|risk|risks|certainty|certain|odds|accuracy|predictive|prediction|predicted|probable|likely)\b/i;

export const ALL_CERTAINTY_WORDS =
  "probability|probabilities|confidence|likelihood|certainty|chance|chances|odds|risk|risks|accuracy|predictive|prediction|predicted|probable|likely";

export const PERCENT_EXPRESSION =
  /(?<![A-Za-z0-9_])(\d+(?:\.\d+)?)(?:\s*(?:-|–|—|to)\s*\d+(?:\.\d+)?)?\s*[-–—]?\s*(%|％|‰|percent\b|percentages?\b)/gi;

export const LEGITIMATE_CLINICAL_MEASUREMENTS =
  /\b(spo2|sp\s*o2|pulse\s*ox|oxygen\s*sat(?:uration)?|room\s*air|fio2|ejection\s*fraction|lvef|ef|hematocrit|hct|lymphocytes?|neutrophils?|eosinophils?|hba1c|fena|tsat|stenosis|occlusion|burns?|tbsa|saline|nacl|dextrose|lidocaine|iv\b|solution|ointment|compliance|adherence)\b/i;

export const PERCENT_WITH_CERTAINTY_AFTER = new RegExp(
  `(?<![A-Za-z0-9_])\\d+(?:\\.\\d+)?(?:\\s*(?:-|–|—|to)\\s*\\d+(?:\\.\\d+)?)?\\s*[-–—]?\\s*(?:%|％|‰|percent\\b|percentages?\\b)\\s+(?:${ALL_CERTAINTY_WORDS})\\b`,
  "gi"
);

export const CERTAINTY_WITH_PERCENT_AFTER = new RegExp(
  `\\b(?:${ALL_CERTAINTY_WORDS})\\s+(?:of\\s+)?(?<![A-Za-z0-9_])\\d+(?:\\.\\d+)?(?:\\s*(?:-|–|—|to)\\s*\\d+(?:\\.\\d+)?)?\\s*[-–—]?\\s*(?:%|％|‰|percent\\b|percentages?\\b)`,
  "gi"
);

/**
 * Sanitizes patient-facing clinical guidance to strictly enforce Zero Probabilities.
 * Replaces raw certainty percentages with safe placeholder "[clinical assessment]",
 * while preserving legitimate physiological measurements (SpO2 98%, LVEF 55%, 0.9% saline).
 */
export function sanitizePatientFacingText(text: string): string {
  if (!text) return "";

  // 1. First replace combined certainty expressions including ranges
  let sanitized = text.replace(PERCENT_WITH_CERTAINTY_AFTER, "[clinical assessment]");
  sanitized = sanitized.replace(CERTAINTY_WITH_PERCENT_AFTER, "[clinical assessment]");

  // 2. Next inspect any remaining percentage expressions
  sanitized = sanitized.replace(PERCENT_EXPRESSION, (match, val, unit, offset, fullStr) => {
    // Check 35-character context window around the match
    const start = Math.max(0, offset - 35);
    const end = Math.min(fullStr.length, offset + match.length + 35);
    const windowText = fullStr.substring(start, end);

    // If context matches legitimate clinical measurement, preserve it
    if (LEGITIMATE_CLINICAL_MEASUREMENTS.test(windowText)) {
      return match;
    }

    // Otherwise suppress raw statistical percentage
    return "[clinical assessment]";
  });

  return sanitized;
}

/**
 * Determines whether an emergency circuit-breaker is active based on
 * response payload or overview state.
 */
export function isEmergencyBreakerTriggered(data: any): boolean {
  if (!data) return false;

  if (
    data.status === "EMERGENCY" ||
    data.status === "EMERGENCY_PERSISTENCE_FAILED" ||
    data.is_emergency_breaker_active === true ||
    data.slot_booking_blocked === true ||
    data.urgency === "EMERGENCY" ||
    data.urgency_level === "EMERGENCY"
  ) {
    return true;
  }

  if (data.assessment && data.assessment.urgency === "EMERGENCY") {
    return true;
  }

  if (data.active_emergency_escalation) {
    const esc = data.active_emergency_escalation;
    if (esc.urgency_level === "EMERGENCY" && esc.status === "unacknowledged") {
      return true;
    }
  }

  return false;
}

/**
 * Helper to determine whether routine OPD booking must be blocked
 * due to an active clinical emergency.
 */
export function isBookingDisabledDuringEmergency(hasEmergency: boolean): boolean {
  return Boolean(hasEmergency);
}

/**
 * Detects whether the backend AI service returned HTTP 503 or fail-closed MODEL_UNAVAILABLE.
 */
export function isServiceUnavailable(errorOrResponse: any): boolean {
  if (!errorOrResponse) return false;

  if (errorOrResponse instanceof ApiError) {
    return errorOrResponse.isFailClosed503 || errorOrResponse.status === 503;
  }

  if (errorOrResponse.status === 503 || errorOrResponse.isFailClosed503 === true) {
    return true;
  }

  if (
    errorOrResponse.status === "MODEL_UNAVAILABLE" ||
    errorOrResponse.ai_assessment_available === false ||
    errorOrResponse.assessment_source === "MODEL_UNAVAILABLE"
  ) {
    return true;
  }

  return false;
}

/**
 * Validates whether a string is a syntactically valid UUID v4.
 */
export function isValidUUIDv4(uuid: string): boolean {
  if (!uuid || typeof uuid !== "string") return false;
  return /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(uuid);
}

/**
 * Validates that an appointment booking date is not in the past and does not exceed 90 days.
 */
export function isDateWithinHorizon(dateInput: string | Date, maxDays = 90): boolean {
  const target = new Date(dateInput);
  if (isNaN(target.getTime())) return false;

  const now = new Date();
  // Normalized to beginning of today
  const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  const maxHorizon = now.getTime() + maxDays * 24 * 60 * 60 * 1000;

  if (target.getTime() < startOfToday) {
    return false;
  }

  if (target.getTime() > maxHorizon) {
    return false;
  }

  return true;
}

/**
 * Validates cloud consent request parameters per backend llm_consent.py rules.
 * ALL_PURPOSES requires comprehensive policy version (e.g. v1.0-comprehensive).
 */
export function validateConsentPayload(
  purpose: string,
  policyVersion: string
): { valid: boolean; reason?: string } {
  if (purpose === "ALL_PURPOSES") {
    if (policyVersion !== "v1.0-comprehensive" && policyVersion !== "v2.0-enterprise-all") {
      return {
        valid: false,
        reason: "Wildcard purpose ALL_PURPOSES requires 'v1.0-comprehensive' policy version",
      };
    }
  }

  if (!policyVersion) {
    return { valid: false, reason: "Consent policy version is required" };
  }

  return { valid: true };
}

/**
 * Validates that a hydrated RAG citation reference contains all required provenance fields.
 */
export function validateCitationSource(citation: any): boolean {
  if (!citation || typeof citation !== "object") return false;

  return (
    typeof citation.document_id === "string" &&
    citation.document_id.trim().length > 0 &&
    typeof citation.source === "string" &&
    citation.source.trim().length > 0 &&
    typeof citation.excerpt === "string" &&
    citation.excerpt.trim().length > 0
  );
}
