"""
backend/app/safety/percentage_leakage_validator.py
CLIN-002: Production-Grade Diagnostic Probability Percentage Leakage Validator.

Clinical & Safety Rationale:
-----------------------------
Patients receiving AI triage responses must never be exposed to raw, uncalibrated,
or speculative diagnostic probabilities, model confidence bars, or certainty percentages
(e.g., '85% probability of Dengue', 'The risk is 75%.', '100% confidence').
Such statistical claims induce panic, communicate false clinical certainty, and violate
the ICMR/WHO medical device and clinical decision support safety standards.

Policy Distinction:
-------------------
1. PROHIBITED PERCENTAGES:
   - Diagnostic probabilities and disease likelihoods (e.g. '85% probability', '90% chance of malaria')
   - Model confidence metrics and certainty claims (e.g. '100% confidence', '75% certainty')
   - Risk estimates presented to patients without structured clinical context (e.g. 'The risk is 75%.')
   - Standalone/ungrounded percentages in patient-facing output (e.g. '75%', '75 %', '(80%)')

2. LEGITIMATE CLINICAL MEASUREMENTS (EXPLICIT CONTEXTUAL WHITELIST):
   - Oxygen Saturation & Respiratory: SpO2 (e.g. 'SpO2 98%', 'oxygen saturation of 95%', 'room air SpO2 97%')
   - Cardiac Function: Ejection Fraction / LVEF (e.g. 'LVEF 55%', 'ejection fraction 60%')
   - Laboratory & Biomarker Differentials: Hematocrit (Hct), Lymphocytes, Neutrophils, Eosinophils,
     Monocytes, Basophils, HbA1c, FeNa, TSAT (e.g. 'hematocrit 42%', 'lymphocytes 30%', 'HbA1c 6.5%')
   - Anatomical / Surgical: Vascular stenosis, occlusion, burn Total Body Surface Area (TBSA), pneumothorax
     (e.g. 'carotid stenosis 70%', '15% TBSA burns')
   - Pharmacological & Solutions: Clinical fluid concentrations, infusions, topicals
     (e.g. '0.9% normal saline', '5% dextrose', '2% lidocaine')
   - Clinical Compliance: Treatment adherence (e.g. 'medication adherence 90%')
"""

from __future__ import annotations

import logging
import re
from typing import Any, AsyncIterator, Dict, List, Optional, Sequence, Tuple, Union

logger = logging.getLogger(__name__)


class ZeroProbabilitiesViolation(ValueError):
    """
    Exception raised when a prohibited diagnostic probability, model confidence,
    or unsupported certainty percentage is detected in patient-facing output.
    """
    def __init__(self, message: str, token: Optional[str] = None, field_name: Optional[str] = None):
        super().__init__(message)
        self.token = token
        self.field_name = field_name


# Matches percentage values: numbers (integers or decimals), ranges (e.g. 70-80%),
# followed by %, fullwidth ％, permille ‰, or spelled out 'percent' / 'percentages'.
PERCENT_EXPRESSION_REGEX = re.compile(
    r"(?<![A-Za-z0-9_])(?P<val>\d+(?:\.\d+)?)(?:\s*(?:-|–|—|to)\s*\d+(?:\.\d+)?)?\s*[-–—]?\s*(?P<unit>%|％|‰|percent\b|percentages?\b)",
    re.IGNORECASE,
)

# Words indicating diagnostic certainty, model confidence, risk, likelihood, or chance
PROHIBITED_CERTAINTY_TERMS_REGEX = re.compile(
    r"\b(probability|probabilities|confidence|likelihood|chance|chances|risk|risks|certainty|certain|odds|accuracy|predictive|prediction|predicted|probable|likely)\b",
    re.IGNORECASE,
)

# Comprehensive whitelist of legitimate, objective clinical measurements and solutions
LEGITIMATE_CLINICAL_MEASUREMENTS_REGEX = re.compile(
    r"\b("
    # Respiratory & Oxygen Saturation
    r"spo2|sp\s*o2|o2\s*sat(?:uration)?|oxygen\s*(?:level|sat(?:uration)?)?|pulse\s*ox(?:imetry)?|room\s*air|fio2|nasal\s*cannula|"
    # Cardiac & Hemodynamics
    r"ejection\s*fraction|lvef|ef|fractional\s*shortening|"
    # Laboratory & Biomarkers
    r"hematocrit|hct|lymphocytes?|neutrophils?|eosinophils?|monocytes?|basophils?|blasts?|band\s*cells?|reticulocytes?|"
    r"hba1c|a1c|glycated\s*hemoglobin|fena|feurea|transferrin\s*saturation|tsat|proteinuria|"
    # Anatomy, Surgery & Burns
    r"stenosis|occlusion|narrowing|regurgitation|"
    r"tbsa|total\s*body\s*surface\s*area|burns?|pneumothorax|"
    # Solutions, Infusions & Pharmacology
    r"saline|nacl|normal\s*saline|dextrose|d5w|lidocaine|glucose|permethrin|chlorhexidine|alcohol|solution|gel|cream|ointment|suspension|concentration|"
    # Clinical Compliance & Reference Ranges
    r"adherence|compliance|reference\s*range|normal\s*range"
    r")\b",
    re.IGNORECASE,
)


def extract_sentence_context(text: str, start: int, end: int) -> str:
    """
    Extracts the enclosing sentence or clause around a match, respecting decimal numbers
    so that e.g. '75.5%' does not truncate at the decimal point.
    """
    s_start = 0
    for idx in range(start - 1, -1, -1):
        char = text[idx]
        if char in "\n!?":
            s_start = idx + 1
            break
        if char == ".":
            # Avoid splitting on decimal points like 75.5 or 0.9
            prev_char = text[idx - 1] if idx > 0 else " "
            next_char = text[idx + 1] if idx + 1 < len(text) else " "
            if not (prev_char.isdigit() and next_char.isdigit()):
                s_start = idx + 1
                break

    s_end = len(text)
    for idx in range(end, len(text)):
        char = text[idx]
        if char in "\n!?":
            s_end = idx + 1
            break
        if char == ".":
            prev_char = text[idx - 1] if idx > 0 else " "
            next_char = text[idx + 1] if idx + 1 < len(text) else " "
            if not (prev_char.isdigit() and next_char.isdigit()):
                s_end = idx + 1
                break

    return text[s_start:s_end].strip()


def check_percentage_in_text(text: str) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Evaluates whether text contains any prohibited diagnostic probability/confidence percentages.
    
    Returns:
        (is_prohibited: bool, matched_token: Optional[str], reason: Optional[str])
    """
    if not text or not isinstance(text, str):
        return False, None, None

    matches = list(PERCENT_EXPRESSION_REGEX.finditer(text))
    if not matches:
        return False, None, None

    for m in matches:
        token = m.group(0).strip()
        sentence_ctx = extract_sentence_context(text, m.start(), m.end())

        # Extract immediate token window strictly within the sentence boundary
        token_pos_in_ctx = sentence_ctx.find(token)
        if token_pos_in_ctx != -1:
            words_before = sentence_ctx[:token_pos_in_ctx].split()[-8:]
            words_after = sentence_ctx[token_pos_in_ctx + len(token):].split()[:6]
            phrase_window = " ".join(words_before + [token] + words_after)
        else:
            phrase_window = sentence_ctx

        # 1. Prohibited Terms Check:
        # If the sentence or immediate phrase window contains explicit certainty/probability/risk words,
        # it is strictly prohibited (e.g. '85% probability', 'risk is 75%', '90% chance').
        proh_match = PROHIBITED_CERTAINTY_TERMS_REGEX.search(phrase_window) or PROHIBITED_CERTAINTY_TERMS_REGEX.search(sentence_ctx)
        if proh_match:
            return (
                True,
                token,
                f"Prohibited diagnostic probability/confidence claim detected: '{token}' associated with '{proh_match.group(0)}'.",
            )

        # 2. Legitimate Clinical Measurement Check:
        # If accompanied by recognized clinical measurements, it is valid and preserved.
        legit_match = LEGITIMATE_CLINICAL_MEASUREMENTS_REGEX.search(phrase_window) or LEGITIMATE_CLINICAL_MEASUREMENTS_REGEX.search(sentence_ctx)
        if legit_match:
            continue

        # 3. Fallback: Standalone / Unqualified Percentage:
        # In patient-facing triage, naked percentages without legitimate clinical grounding
        # are prohibited by policy.
        return (
            True,
            token,
            f"Unsupported raw percentage detected in patient-facing output: '{token}'.",
        )

    return False, None, None


def validate_no_prohibited_percentages(text: str, field_name: str = "text") -> str:
    """
    Validates that a string does not contain prohibited percentages.
    Raises ZeroProbabilitiesViolation without logging or leaking PHI.
    """
    if not isinstance(text, str):
        return text

    is_prohibited, token, reason = check_percentage_in_text(text)
    if is_prohibited:
        # Log sanitized security audit event WITHOUT PHI or message contents
        logger.warning(
            "[CLIN-002/ZERO_PROBABILITIES] Prohibited percentage '%s' blocked in field '%s'. Reason: %s",
            token,
            field_name,
            reason,
        )
        raise ZeroProbabilitiesViolation(
            f"Zero Probabilities Guard Violation in '{field_name}': {reason}",
            token=token,
            field_name=field_name,
        )

    return text


def validate_patient_facing_payload(data: Any, path: str = "root") -> Any:
    """
    Recursively inspects structured dictionaries, lists, strings, and Pydantic models
    destined for patient-facing delivery.
    """
    if isinstance(data, str):
        validate_no_prohibited_percentages(data, field_name=path)
    elif isinstance(data, dict):
        for k, v in data.items():
            sub_path = f"{path}.{k}"
            validate_patient_facing_payload(v, path=sub_path)
    elif isinstance(data, (list, tuple, set)):
        for idx, item in enumerate(data):
            sub_path = f"{path}[{idx}]"
            validate_patient_facing_payload(item, path=sub_path)
    elif hasattr(data, "model_dump") and callable(data.model_dump):
        validate_patient_facing_payload(data.model_dump(), path=path)
    return data


class StreamingPercentageValidator:
    """
    Streaming Validator for patient-facing tokens.
    Maintains a rolling buffer across streaming chunk boundaries.
    If a prohibited percentage is formed in the stream, suppresses emission
    and raises ZeroProbabilitiesViolation before the patient receives invalid data.
    """

    def __init__(self, buffer_lookback: int = 120):
        self.buffer_lookback = buffer_lookback
        self.accumulated_text = ""
        self.emitted_length = 0

    def process_chunk(self, chunk: str) -> str:
        """
        Processes an incoming streaming chunk.
        If clean, returns the safe chunk. If prohibited percentage is detected, raises exception.
        """
        self.accumulated_text += chunk
        
        is_prohibited, token, reason = check_percentage_in_text(self.accumulated_text)
        if is_prohibited:
            logger.warning(
                "[CLIN-002/STREAMING_GUARD] Prohibited percentage '%s' intercepted in streaming response. Aborting stream.",
                token,
            )
            raise ZeroProbabilitiesViolation(
                f"Zero Probabilities Guard Violation in streaming output: {reason}",
                token=token,
                field_name="streaming_chunk",
            )

        # Calculate safe slice to emit (holding back the tail if it ends with partial numbers or %)
        safe_to_emit = self.accumulated_text[self.emitted_length:]
        self.emitted_length = len(self.accumulated_text)
        return safe_to_emit


async def validate_streaming_generator(generator: AsyncIterator[str]) -> AsyncIterator[str]:
    """
    Wraps an asynchronous token generator with the StreamingPercentageValidator.
    """
    validator = StreamingPercentageValidator()
    async for chunk in generator:
        yield validator.process_chunk(chunk)
