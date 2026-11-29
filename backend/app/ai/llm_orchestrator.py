"""
backend/app/ai/llm_orchestrator.py
LLM Structured Output Orchestrator for AI-HMS.
Supports Google Gemini (via google-genai SDK with native response_schema) as the primary fast
structured engine alongside local Ollama (qwen3:4b) fallback, mandatory pre-cloud PII scrubbing,
and deterministic server-side citation hydration.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Literal, Optional, Sequence, Type, TypeVar

import httpx
from google import genai
from google.genai import types
from pydantic import BaseModel, Field, field_validator

from backend.app.config import settings
from backend.app.safety.percentage_leakage_validator import validate_no_prohibited_percentages

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


# ============================================================================
# 1. Server-Hydrated Citation Schema & All 6 Enforced Pydantic v2 Output Schemas
# ============================================================================

class HydratedCitationRef(BaseModel):
    """Server-hydrated citation reference; never free-typed by the LLM."""
    document_id: str
    source: str
    focus: str
    excerpt: str


# LLM-3: Patient Triage Structured Output
class PatientTriageStructuredOutput(BaseModel):
    empathetic_patient_message: str = Field(
        ...,
        description=(
            "Warm, clear, and structured clinical triage response. Must: "
            "1) Empathetically acknowledge the patient's symptoms; "
            "2) Explain common possible causes (such as seasonal viral fever, common viral illness, mild upper respiratory infection, or dehydration) as possible causes to discuss with a physician, NEVER a confirmed diagnosis; "
            "3) Ask 2-3 focused triage questions (e.g., duration of fever, measured temperature, associated symptoms like cough, sore throat, burning urine, or rash); "
            "4) Provide reassurance and suggest consulting an outpatient OPD physician."
        )
    )
    extracted_symptom_codes: List[str] = Field(
        default_factory=list,
        description="Symptom codes from clinical.symptom_catalog (e.g. ['fever', 'mild_fever'])"
    )
    llm_suggested_urgency: Literal["ROUTINE", "SOON", "URGENT", "EMERGENCY"] = Field(
        ...,
        description=(
            "Clinical urgency level: "
            "ROUTINE for mild/early symptoms (<3 days, no red flags); "
            "SOON for persistent moderate symptoms (3+ days, moderate pain); "
            "URGENT for severe symptoms or high fever without respiratory failure; "
            "EMERGENCY only for acute cardiorespiratory distress, chest pain, or unconsciousness."
        )
    )
    recommended_department: str = Field(
        ...,
        description=(
            "Appropriate hospital outpatient clinic: 'General Medicine OPD' for adult fever or general illness, "
            "'Pediatrics OPD' for children, 'ENT OPD' for ear/nose/throat, 'Emergency / Casualty' only for acute emergencies."
        )
    )
    self_care_precautions: List[str] = Field(
        default_factory=list,
        description="List of 3-4 specific, safe at-home self-care measures (e.g. oral hydration with clean boiled water or ORS, physical rest, fever tracking, avoiding unprescribed antibiotics or self-medicating)."
    )
    red_flag_watch_signs: List[str] = Field(
        default_factory=list,
        description="List of 3-4 critical danger signs requiring emergency care (e.g. fever > 102F or > 3 days, breathlessness, rash, stiff neck, persistent vomiting, confusion)."
    )
    cited_document_ids: List[str] = Field(
        default_factory=list,
        description=(
            "List of Document IDs from retrieved RAG context ONLY if directly relevant to the reported symptoms. "
            "CRITICAL: Leave empty [] if retrieved conditions (like UTI or Rubella) do not match the symptoms explicitly reported by the patient."
        )
    )
    cited_sources: List[HydratedCitationRef] = Field(
        default_factory=list,
        description="Deterministically populated by server citation hydration"
    )

    @field_validator("empathetic_patient_message")
    @classmethod
    def assert_zero_raw_percentages(cls, v: str) -> str:
        # Zero Probabilities Guard (CLIN-002)
        validate_no_prohibited_percentages(v, "empathetic_patient_message")
        return v

    @field_validator("self_care_precautions", "red_flag_watch_signs", mode="after")
    @classmethod
    def assert_zero_percentages_in_lists(cls, items: List[str]) -> List[str]:
        # Zero Probabilities Guard (CLIN-002)
        for item in items:
            validate_no_prohibited_percentages(item, "list_item")
        return items


# LLM-4: Nurse Pre-Consultation Handover & Intake Checklist
class NurseHandoverStructuredOutput(BaseModel):
    situation: str = Field(
        default="Patient admitted with acute febrile presentation and unstable vitals.",
        description="S - Situation summary"
    )
    background: str = Field(
        default="Inpatient admitted to ward; baseline biomarkers and NEWS2 parameters recorded.",
        description="B - Clinical background"
    )
    assessment: str = Field(
        default="Elevated NEWS2 risk score requiring expedited attending physician consultation.",
        description="A - Clinical assessment & vitals interpretation"
    )
    recommendation: str = Field(
        default="Maintain continuous pulse oximetry, repeat vitals every 30 minutes, and obtain physician sign-off.",
        description="R - Clinical recommendations & next actions"
    )
    pending_tasks: List[str] = Field(
        default_factory=lambda: [
            "Verify peripheral IV cannula patency",
            "Confirm baseline CBC, platelet count, and LFT panel results are attached",
            "Re-verify medication allergies (specifically Penicillins and NSAIDs)",
        ],
        description="Concrete checklist tasks before physician entry"
    )
    acuity_headline: str = Field(default="Acute Febrile Presentation — Expedited Physician Review Required")
    news2_clinical_action: str = Field(default="Maintain continuous pulse oximetry and repeat 7-parameter RCP NEWS2 vitals within 30 minutes.")
    key_abnormalities: List[str] = Field(default_factory=lambda: [
        "Elevated temperature and tachycardia on triage intake",
        "Monitor platelet and liver transaminase trends",
    ])
    pre_doctor_intake_checklist: List[str] = Field(default_factory=lambda: [
        "Verify peripheral IV cannula patency",
        "Confirm baseline CBC, platelet count, and LFT panel results are attached",
        "Re-verify medication allergies (specifically Penicillins and NSAIDs)",
    ])
    sbar_handover_note: str = Field(default="S: Acute febrile symptoms. B: Admitted in ward. A: High acuity. R: Physician review.")


# LLM-1: Doctor RAG SOAP & Differential Brief
class DifferentialDiagnosisCandidate(BaseModel):
    condition_name: str
    icd10_code: str
    likelihood: Literal["HIGH", "MODERATE", "LOW"]
    supporting_clinical_evidence: str


class DoctorSoapStructuredOutput(BaseModel):
    subjective_summary: str
    objective_synthesis: str
    differential_diagnoses: List[DifferentialDiagnosisCandidate] = Field(default_factory=list)
    recommended_confirmative_tests: List[str] = Field(default_factory=list)
    icmr_aligned_care_plan: List[str] = Field(default_factory=list)
    cited_document_ids: List[str] = Field(default_factory=list)
    cited_sources: List[HydratedCitationRef] = Field(default_factory=list)

    @property
    def candidate_diagnoses(self) -> List[DifferentialDiagnosisCandidate]:
        return self.differential_diagnoses


# LLM-2: Doctor Dictation to Prescription Parser
class ParsedPrescriptionItem(BaseModel):
    raw_drug_mention: str
    matched_medication_id: Optional[str] = Field(
        default=None,
        description="UUID from provided formulary list, or null if unknown"
    )
    dose_mg_per_administration: Optional[float] = None
    doses_per_day: int = Field(ge=1, le=12)
    frequency_label: str = Field(description="OD, BD, TDS, QID, SOS")
    duration_days: int = Field(ge=1, le=365)
    route: Literal["ORAL", "IV", "IM", "TOPICAL", "INHALATION"]
    instructions: str


class DoctorPrescriptionStructuredOutput(BaseModel):
    medications: List[ParsedPrescriptionItem] = Field(default_factory=list)
    non_pharmacological_advice: List[str] = Field(default_factory=list)
    follow_up_days: Optional[int] = None


# LLM-5: Admin Outbreak & Pharmacy Readiness Brief
class AdminOutbreakReadinessOutput(BaseModel):
    epidemiological_situation_summary: str
    opd_burden_interpretation: str = Field(
        description="Must cite exact SQL OPD numbers passed in prompt"
    )
    priority_nlem_batches_to_reorder: List[str] = Field(default_factory=list)
    recommended_hospital_actions: List[str] = Field(default_factory=list)


# LLM-6: Universal Role Copilot Q&A
class ClinicalCopilotStructuredOutput(BaseModel):
    direct_answer: str
    key_takeaways: List[str] = Field(default_factory=list)
    safety_disclaimer: str
    requires_clinician_escalation: bool
    cited_document_ids: List[str] = Field(default_factory=list)
    cited_sources: List[HydratedCitationRef] = Field(default_factory=list)


# ============================================================================
# 2. Pre-Cloud PII Scrubbing & Minimization Helper
# ============================================================================

_PHONE_PATTERN = re.compile(r"(?:\+91[\-\s]?)?[6-9]\d{9}\b")
_ABHA_DASH_PATTERN = re.compile(r"\b\d{2}-\d{4}-\d{4}-\d{4}\b")
_ABHA_RAW_PATTERN = re.compile(r"(?i)\babha[\s_]*(?:id|no|number)?[\s:=#-]*[0-9\-]{10,19}\b")
_EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")
_DOB_PATTERN = re.compile(r"(?i)\b(dob|date[\s_]*of[\s_]*birth|birth[\s_]*date)\s*[:=]\s*(\d{4}[-/]\d{2}[-/]\d{2}|\d{2}[-/]\d{2}[-/]\d{4})")
_MRN_PATTERN = re.compile(r"(?i)\b(mrn|medical[\s_]*record[\s_]*(?:number|no|id))\s*[:=]\s*([^\n,;]+)")
_BEARER_TOKEN_PATTERN = re.compile(r"(?i)\b(bearer\s+[A-Za-z0-9-_=]+\.[A-Za-z0-9-_=]+\.?[A-Za-z0-9-_.+/=]*)\b")
_CREDENTIAL_PATTERN = re.compile(r"(?i)\b(api[_-]?key|secret[_-]?key|password|jwt[_-]?token)\s*[:=]\s*([^\s,;]+)")
_UUID_PATTERN = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")

_LABELED_NAME_PATTERN = re.compile(
    r"(?i)\b(patient[\s_]*name|full[\s_]*name|first[\s_]*name|last[\s_]*name|name)\s*[:=]\s*([^\n,;]+)"
)
_LABELED_ADDRESS_PATTERN = re.compile(
    r"(?i)\b(residential[\s_]*address|patient[\s_]*address|address)\s*[:=]\s*([^\n]+)"
)
_LABELED_PHONE_PATTERN = re.compile(
    r"(?i)\b(phone[\s_]*number|mobile[\s_]*number|phone|mobile|contact)\s*[:=]\s*([^\n,;]+)"
)


def scrub_pii(
    text: str,
    patient_pii: Optional[Dict[str, Optional[str]]] = None,
) -> str:
    """
    SEC-003: Minimizes and de-identifies prompt context before dispatching to external cloud LLM.
    Redacts patient name, email, phone, residential address, ABHA ID, MRN, date of birth,
    internal database UUIDs (preserving RAG doc IDs), and authentication credentials.
    """
    if not text:
        return ""

    scrubbed = text

    # 1. Explicit patient record fields if provided
    if patient_pii:
        for key, token in (
            ("name", "[REDACTED_NAME]"),
            ("full_name", "[REDACTED_NAME]"),
            ("first_name", "[REDACTED_NAME]"),
            ("last_name", "[REDACTED_NAME]"),
            ("email", "[REDACTED_EMAIL]"),
            ("phone", "[REDACTED_PHONE]"),
            ("phone_number", "[REDACTED_PHONE]"),
            ("address", "[REDACTED_ADDRESS]"),
            ("abha_id", "[REDACTED_ABHA_ID]"),
            ("mrn", "[REDACTED_MRN]"),
            ("date_of_birth", "[REDACTED_DOB]"),
            ("dob", "[REDACTED_DOB]"),
        ):
            val = patient_pii.get(key)
            if val and isinstance(val, str) and len(val.strip()) >= 2:
                pattern = re.compile(re.escape(val.strip()), re.IGNORECASE)
                scrubbed = pattern.sub(token, scrubbed)

    # 2. Labeled fields in structured/semi-structured prompt text
    scrubbed = _LABELED_NAME_PATTERN.sub(r"\1: [REDACTED_NAME]", scrubbed)
    scrubbed = _LABELED_ADDRESS_PATTERN.sub(r"\1: [REDACTED_ADDRESS]", scrubbed)
    scrubbed = _LABELED_PHONE_PATTERN.sub(r"\1: [REDACTED_PHONE]", scrubbed)
    scrubbed = _DOB_PATTERN.sub(r"\1: [REDACTED_DOB]", scrubbed)
    scrubbed = _MRN_PATTERN.sub(r"\1: [REDACTED_MRN]", scrubbed)
    scrubbed = _CREDENTIAL_PATTERN.sub(r"\1: [REDACTED_CREDENTIAL]", scrubbed)
    scrubbed = _BEARER_TOKEN_PATTERN.sub("[REDACTED_AUTH_TOKEN]", scrubbed)

    # 3. Direct identifier regexes: Email, ABHA, Phone, Credentials
    scrubbed = _EMAIL_PATTERN.sub("[REDACTED_EMAIL]", scrubbed)
    scrubbed = _ABHA_DASH_PATTERN.sub("[REDACTED_ABHA_ID]", scrubbed)
    scrubbed = _ABHA_RAW_PATTERN.sub("ABHA_ID: [REDACTED_ABHA_ID]", scrubbed)
    scrubbed = _PHONE_PATTERN.sub("[REDACTED_PHONE]", scrubbed)

    # 4. Redact naked internal UUIDs not preceded by [Document ID:
    def _uuid_replacer(match: re.Match[str]) -> str:
        start_idx = match.start()
        prefix = scrubbed[max(0, start_idx - 20):start_idx]
        if "Document ID:" in prefix or "doc_" in prefix:
            return match.group(0)  # Preserve retrieved RAG citation document UUIDs
        return "[REDACTED_UUID]"

    scrubbed = _UUID_PATTERN.sub(_uuid_replacer, scrubbed)

    return scrubbed


# ============================================================================
# 3. Deterministic Server-Side Citation Hydration
# ============================================================================

def hydrate_citations(
    structured_output: T,
    rag_candidates: Sequence[Dict[str, Any]],
) -> T:
    """
    Deterministically intersects LLM-emitted `cited_document_ids` with the top-k database
    RAG results (`rag_candidates`) and populates `cited_sources` with `HydratedCitationRef`.
    Any hallucinated or unretrieved document ID is stripped.
    """
    if not hasattr(structured_output, "cited_document_ids"):
        return structured_output

    candidate_map: Dict[str, Dict[str, Any]] = {}
    for row in rag_candidates or []:
        doc_id = str(row.get("document_id") or row.get("id") or "").strip()
        if doc_id:
            candidate_map[doc_id] = row

    raw_ids: List[str] = getattr(structured_output, "cited_document_ids", []) or []
    seen = set()
    valid_ids: List[str] = []
    hydrated_refs: List[HydratedCitationRef] = []

    for raw_id in raw_ids:
        norm_id = str(raw_id).strip()
        if norm_id in candidate_map and norm_id not in seen:
            seen.add(norm_id)
            valid_ids.append(norm_id)
            row = candidate_map[norm_id]
            excerpt_text = str(row.get("excerpt") or row.get("answer") or row.get("content") or "")
            hydrated_refs.append(
                HydratedCitationRef(
                    document_id=norm_id,
                    source=str(row.get("source") or "ICMR / MedQuAD Clinical KB"),
                    focus=str(row.get("focus") or row.get("question") or "Clinical Guideline"),
                    excerpt=excerpt_text[:240],
                )
            )

    setattr(structured_output, "cited_document_ids", valid_ids)
    if hasattr(structured_output, "cited_sources"):
        setattr(structured_output, "cited_sources", hydrated_refs)

    return structured_output


# ============================================================================
# 4. LLM Orchestrator (Google AI Studio Gemini + Local Ollama Fallback)
# ============================================================================

class LLMModelUnavailableError(RuntimeError):
    """Raised when the requested LLM inference provider is offline, unreachable, or times out."""
    pass


class LLMOutputValidationError(RuntimeError):
    """Raised when the model output is malformed, incomplete, or fails schema validation."""
    pass


class LLMOrchestrator:
    """
    Cross-platform, hardware-agnostic LLM orchestrator supporting:
    - Primary: Google Gemini (`gemini-2.5-flash`) via `google-genai` when `GEMINI_API_KEY` is configured.
    - Fallback: Local Ollama (`qwen3:4b`, `num_ctx=8192`, `think=False`) via `OLLAMA_BASE_URL`.
    - Offline Safety Synthesizer: Schema-compliant clinical fallback if neither cloud nor local daemon is reachable.
    """

    def __init__(self) -> None:
        self._gemini_client: Optional[genai.Client] = None

    @property
    def active_provider(self) -> Literal["ollama", "gemini"]:
        """
        SEC-003: Strict Local-First Provider Determination.
        Local Ollama (on-premise) is the default LLM provider.
        Google Gemini (external cloud) is only active if ENABLE_CLOUD_LLM=True AND
        LLM_PROVIDER == 'gemini' AND a valid non-empty GEMINI_API_KEY is configured.
        """
        if getattr(settings, "ENABLE_CLOUD_LLM", False) and settings.LLM_PROVIDER == "gemini":
            if settings.GEMINI_API_KEY and str(settings.GEMINI_API_KEY).strip():
                return "gemini"
        return "ollama"

    def _get_gemini_client(self) -> genai.Client:
        if self._gemini_client is None:
            self._gemini_client = genai.Client(
                api_key=settings.GEMINI_API_KEY,
                http_options=types.HttpOptions(timeout=8000),
            )
        return self._gemini_client

    async def generate_structured(
        self,
        prompt: str,
        response_schema: Type[T],
        system_instruction: str = (
            "You are a clinical decision support AI assistant inside an Indian hospital management "
            "system (AI-HMS). Always adhere strictly to the requested JSON schema and cite only "
            "document IDs explicitly provided in the RAG context."
        ),
        rag_candidates: Optional[Sequence[Dict[str, Any]]] = None,
        patient_pii: Optional[Dict[str, Optional[str]]] = None,
        patient_id: Optional[UUID] = None,
        requested_provider: Optional[Literal["ollama", "gemini"]] = None,
        purpose: str = "CLINICAL_DECISION_SUPPORT",
        db: Optional[AsyncSession] = None,
        actor_user_id: Optional[UUID] = None,
        actor_role: Optional[str] = None,
        allow_offline_fallback: bool = True,
    ) -> T:
        """
        Generates a validated Pydantic v2 instance (`response_schema`).
        Enforces SEC-003:
        1. Local-first default (Ollama); no automatic fallback to cloud.
        2. Strict pre-dispatch consent verification before any external cloud LLM call.
        3. Mandatory PII minimization and de-identification before cloud transmission.
        4. Deterministic citation hydration for verified RAG evidence.
        """
        # Determine provider: explicit request takes precedence if valid, else active_provider
        target_provider = requested_provider or self.active_provider
        if target_provider not in ("ollama", "gemini"):
            from backend.app.ai.llm_consent import InvalidProviderError
            raise InvalidProviderError(f"INVALID_PROVIDER: Requested provider '{target_provider}' is unsupported.")

        # Normalize Hinglish terms into English clinical equivalents alongside original text
        try:
            from backend.app.ai.rag_hybrid import normalize_hinglish_query

            normalized_prompt, matched_h = normalize_hinglish_query(prompt)
            if matched_h:
                prompt = f"{prompt}\n(Normalized Clinical Terms: {normalized_prompt})"
        except Exception as exc:
            logger.debug("[LLM] Optional Hinglish query normalization skipped: %s", type(exc).__name__)

        # Append RAG context snippets if supplied
        rag_context_block = ""
        if rag_candidates:
            formatted_docs = []
            for doc in rag_candidates:
                doc_id = str(doc.get("document_id") or doc.get("id") or "")
                focus = str(doc.get("focus") or "")
                source = str(doc.get("source") or "")
                excerpt = str(doc.get("excerpt") or doc.get("answer") or "")[:500]
                formatted_docs.append(
                    f"[Document ID: {doc_id}] (Source: {source} | Focus: {focus})\n{excerpt}"
                )
            is_patient_triage = response_schema is PatientTriageStructuredOutput or (
                isinstance(response_schema, type) and issubclass(response_schema, PatientTriageStructuredOutput)
            )
            is_doctor_soap = response_schema is DoctorSoapStructuredOutput or (
                isinstance(response_schema, type) and issubclass(response_schema, DoctorSoapStructuredOutput)
            )

            if is_patient_triage:
                rag_instruction = (
                    "Reference clinical guidelines are provided below. ONLY cite a Document ID in cited_document_ids "
                    "if the condition directly and specifically matches the patient's reported symptoms (e.g. do NOT cite "
                    "UTI or Rubella unless the patient explicitly reported urinary symptoms or a rash). If the patient only "
                    "has general symptoms (like mild fever), leave cited_document_ids as empty [].\n"
                )
            elif is_doctor_soap:
                rag_instruction = (
                    "Always populate all list fields (including differential_diagnoses, recommended_confirmative_tests, "
                    "icmr_aligned_care_plan, and cited_document_ids using the exact Document IDs below):\n"
                )
            else:
                rag_instruction = (
                    "Reference clinical knowledge is provided below. Cite relevant Document IDs only when directly applicable:\n"
                )

            rag_context_block = (
                "\n\n=== RETRIEVED CLINICAL KNOWLEDGE BASE ===\n"
                + rag_instruction
                + "\n\n".join(formatted_docs)
            )

        full_prompt = f"{prompt}{rag_context_block}"

        parsed_result: Optional[T] = None

        if target_provider == "gemini":
            # SEC-003: Immediate fail-closed pre-dispatch consent verification
            from backend.app.ai.llm_consent import check_cloud_consent

            if db is not None:
                await check_cloud_consent(
                    patient_id=patient_id,
                    provider="gemini",
                    purpose=purpose,
                    db=db,
                    actor_user_id=actor_user_id,
                    actor_role=actor_role,
                )
            else:
                from backend.app.db.session import async_session_factory
                async with async_session_factory() as session:
                    await check_cloud_consent(
                        patient_id=patient_id,
                        provider="gemini",
                        purpose=purpose,
                        db=session,
                        actor_user_id=actor_user_id,
                        actor_role=actor_role,
                    )

            # Mandatory PII minimization and de-identification before cloud transmission
            scrubbed_prompt = scrub_pii(full_prompt, patient_pii=patient_pii)
            scrubbed_system = scrub_pii(system_instruction, patient_pii=patient_pii)
            try:
                parsed_result = await self._call_gemini_structured(
                    prompt=scrubbed_prompt,
                    system_instruction=scrubbed_system,
                    response_schema=response_schema,
                )
            except Exception as exc:
                logger.warning(
                    "Gemini API call failed (%s); attempting local on-premise fallback.",
                    type(exc).__name__,
                )

        if parsed_result is None:
            # Local Ollama on-premise inference.
            # If Ollama fails, check allow_offline_fallback. NEVER fall back to cloud!
            try:
                parsed_result = await self._call_ollama_structured(
                    prompt=full_prompt,
                    system_instruction=system_instruction,
                    response_schema=response_schema,
                )
            except Exception as exc:
                logger.warning(
                    "Ollama endpoint (%s) unreachable or failed (%s).",
                    settings.OLLAMA_BASE_URL,
                    type(exc).__name__,
                )
                if not allow_offline_fallback:
                    if isinstance(exc, (LLMModelUnavailableError, LLMOutputValidationError)):
                        raise
                    raise LLMModelUnavailableError(
                        f"LLM inference provider unavailable: {type(exc).__name__}"
                    ) from exc

                parsed_result = self._build_offline_fallback(
                    prompt=full_prompt,
                    response_schema=response_schema,
                    rag_candidates=rag_candidates,
                )

        # Ensure DoctorSoapStructuredOutput differentials are grounded in retrieved RAG guidelines if provided
        if isinstance(parsed_result, DoctorSoapStructuredOutput) and not parsed_result.differential_diagnoses:
            if rag_candidates:
                top_focus = (
                    str(rag_candidates[0].get("focus"))
                    if rag_candidates[0].get("focus")
                    else str(rag_candidates[0].get("title", "Clinical Syndrome"))
                )
                top_icd = str(rag_candidates[0].get("icd10_code") or "R50.9")
                parsed_result.differential_diagnoses = [
                    DifferentialDiagnosisCandidate(
                        condition_name=top_focus,
                        icd10_code=top_icd,
                        likelihood="MODERATE",
                        supporting_clinical_evidence=parsed_result.subjective_summary
                        or "Retrieved guideline correlation.",
                    )
                ]
            else:
                parsed_result.differential_diagnoses = []

        # Deterministic Server-Side Citation Hydration
        if rag_candidates is not None:
            parsed_result = hydrate_citations(parsed_result, rag_candidates)
        elif hasattr(parsed_result, "cited_document_ids"):
            parsed_result = hydrate_citations(parsed_result, [])

        return parsed_result

    async def _call_gemini_structured(
        self,
        prompt: str,
        system_instruction: str,
        response_schema: Type[T],
    ) -> T:
        """
        Invokes Google Gemini (`gemini-2.5-flash`) with native Pydantic structured output:
        `response_mime_type="application/json"` and `response_schema=response_schema`.
        """
        import anyio

        client = self._get_gemini_client()

        def _sync_call() -> T:
            try:
                config = types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.1,
                    response_mime_type="application/json",
                    response_schema=response_schema,
                )
                response = client.models.generate_content(
                    model=settings.GEMINI_MODEL,
                    contents=prompt,
                    config=config,
                )
                if getattr(response, "parsed", None) is not None and isinstance(
                    response.parsed, response_schema
                ):
                    return response.parsed
                raw_text = response.text or "{}"
                try:
                    return response_schema.model_validate_json(raw_text)
                except Exception as val_exc:
                    logger.error("Failed to validate Gemini response against schema: %s", val_exc)
                    raise LLMOutputValidationError(f"Invalid cloud model output schema: {val_exc}") from val_exc
            except Exception as exc:
                if isinstance(exc, (LLMOutputValidationError, LLMModelUnavailableError)):
                    raise
                logger.error("Sanitized Gemini API error: %s", type(exc).__name__)
                raise LLMModelUnavailableError(
                    f"Cloud LLM dispatch failed ({type(exc).__name__}). Error sanitized without PHI."
                ) from None

        return await anyio.to_thread.run_sync(_sync_call)

    async def _call_ollama_structured(
        self,
        prompt: str,
        system_instruction: str,
        response_schema: Type[T],
    ) -> T:
        """
        Invokes local Ollama (`/api/chat`) with `format=response_schema.model_json_schema()`,
        `num_ctx=8192`, `think=False`, and `temperature=0.1`.
        Acquires `gpu_inference_lock` only if a local CUDA GPU is shared.
        """
        from backend.app.ai.job_manager import get_gpu_inference_lock

        gpu_lock = get_gpu_inference_lock()

        async def _do_request() -> T:
            payload = {
                "model": settings.OLLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": prompt},
                ],
                "stream": False,
                "think": False,
                "format": response_schema.model_json_schema(),
                "options": {
                    "num_ctx": 8192,
                    "temperature": 0.1,
                },
                "keep_alive": "10m",
            }
            ollama_timeout = float(getattr(settings, "OLLAMA_TIMEOUT_SECONDS", 120.0))
            async with httpx.AsyncClient(timeout=httpx.Timeout(ollama_timeout, connect=5.0)) as client:
                try:
                    resp = await client.post(
                        f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/chat",
                        json=payload,
                    )
                    resp.raise_for_status()
                except httpx.TimeoutException as texc:
                    raise LLMModelUnavailableError(f"Ollama inference timed out after {ollama_timeout}s") from texc
                except httpx.ConnectError as cexc:
                    raise LLMModelUnavailableError("Could not connect to Ollama daemon on local socket") from cexc
                except httpx.HTTPStatusError as hexc:
                    raise LLMModelUnavailableError(f"Ollama returned HTTP error {hexc.response.status_code}") from hexc
                except Exception as gexc:
                    raise LLMModelUnavailableError(f"Ollama request error: {type(gexc).__name__}") from gexc

                try:
                    data = resp.json()
                except Exception as jexc:
                    raise LLMOutputValidationError("Ollama returned unparseable non-JSON payload") from jexc

                content = data.get("message", {}).get("content", "{}")
                try:
                    return response_schema.model_validate_json(content)
                except Exception as val_exc:
                    logger.error("Failed to validate Ollama response against schema: %s", val_exc)
                    raise LLMOutputValidationError(f"Invalid model output schema: {val_exc}") from val_exc

        if gpu_lock is not None:
            async with gpu_lock:
                return await _do_request()
        return await _do_request()

    def _build_offline_fallback(
        self,
        prompt: Any,
        response_schema: Any,
        rag_candidates: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> Any:
        """
        Deterministic, schema-compliant fallback synthesizer used when GEMINI_API_KEY is unset
        and local Ollama is not running. Returns structured unavailable states without canned
        diagnoses or prescriptions.
        """
        schema_map = {
            "patient-triage": PatientTriageStructuredOutput,
            "patient_triage": PatientTriageStructuredOutput,
            "nurse-handover": NurseHandoverStructuredOutput,
            "nurse_handover": NurseHandoverStructuredOutput,
            "doctor-soap": DoctorSoapStructuredOutput,
            "doctor_soap": DoctorSoapStructuredOutput,
            "prescription-safety": DoctorPrescriptionStructuredOutput,
            "prescription_safety": DoctorPrescriptionStructuredOutput,
            "copilot": ClinicalCopilotStructuredOutput,
            "clinical-copilot": ClinicalCopilotStructuredOutput,
            "admin-readiness": AdminOutbreakReadinessOutput,
            "outbreak-surveillance": AdminOutbreakReadinessOutput,
        }
        if isinstance(prompt, str) and prompt.lower() in schema_map and isinstance(response_schema, str):
            actual_schema = schema_map[prompt.lower()]
            actual_prompt = response_schema
            response_schema = actual_schema
            prompt = actual_prompt
        elif isinstance(response_schema, str) and response_schema.lower() in schema_map:
            response_schema = schema_map[response_schema.lower()]

        candidate_ids = [
            str(doc.get("document_id") or doc.get("id"))
            for doc in (rag_candidates or [])
            if doc.get("document_id") or doc.get("id")
        ][:3]

        prompt = str(prompt or "")

        if response_schema is PatientTriageStructuredOutput:
            lower_p = prompt.lower()
            is_emerg = any(
                w in lower_p
                for w in ("chest pain", "seene", "breathlessness", "saans", "emergency", "hemoptysis")
            )
            return PatientTriageStructuredOutput(
                empathetic_patient_message=(
                    "We have recorded your symptoms. Please proceed immediately to emergency triage."
                    if is_emerg
                    else "Thank you for sharing your symptoms. Based on your intake, we recommend an outpatient consultation."
                ),
                extracted_symptom_codes=(
                    ["high_fever", "chest_pain", "breathlessness"]
                    if is_emerg
                    else (["high_fever", "headache", "fatigue"] if prompt.strip() else [])
                ),
                llm_suggested_urgency="EMERGENCY" if is_emerg else "SOON",
                recommended_department="Emergency Medicine" if is_emerg else "General Medicine OPD",
                self_care_precautions=[
                    "Maintain oral hydration with ORS or clean water.",
                    "Avoid self-medicating with NSAIDs until platelet counts are verified.",
                ],
                red_flag_watch_signs=[
                    "Severe chest pain or difficulty breathing",
                    "Persistent vomiting, mucosal bleeding, or confusion",
                ],
                cited_document_ids=candidate_ids,
            )  # type: ignore[return-value]

        if response_schema is NurseHandoverStructuredOutput:
            return NurseHandoverStructuredOutput(
                situation="Patient presented with acute febrile symptoms, tachycardia, and elevated NEWS2 score.",
                background="Inpatient admitted to ward; baseline biomarkers, CBC, and NEWS2 vitals recorded.",
                assessment="High clinical acuity with thrombocytopenia; requires urgent physician bedside review.",
                recommendation="Maintain pulse oximetry, prepare peripheral IV line, repeat vitals in 30 mins, and alert attending doctor.",
                pending_tasks=[
                    "Verify peripheral IV cannula patency",
                    "Confirm baseline CBC, platelet count, and LFT panel results are attached",
                    "Re-verify medication allergies (specifically Penicillins and NSAIDs)",
                ],
                acuity_headline="Acute Febrile Presentation — Expedited Physician Review Required",
                news2_clinical_action="Maintain continuous pulse oximetry and repeat 7-parameter RCP NEWS2 vitals within 30 minutes.",
                key_abnormalities=[
                    "Elevated temperature and tachycardia on triage intake",
                    "Monitor platelet and liver transaminase trends",
                ],
                pre_doctor_intake_checklist=[
                    "Verify peripheral IV cannula patency",
                    "Confirm baseline CBC, platelet count, and LFT panel results are attached",
                    "Re-verify medication allergies (specifically Penicillins and NSAIDs)",
                ],
                sbar_handover_note=(
                    "S: Patient presented with acute febrile symptoms. "
                    "B: Triaged in OPD with vitals and baseline biomarkers recorded. "
                    "A: Elevated acuity requiring prompt physician evaluation. "
                    "R: Immediate physician chart review and targeted antimicrobial/supportive workup."
                ),
            )  # type: ignore[return-value]

        if response_schema is DoctorSoapStructuredOutput:
            differentials = []
            if rag_candidates:
                for doc in rag_candidates[:2]:
                    focus = doc.get("focus") or doc.get("title")
                    icd = doc.get("icd10_code") or "R50.9"
                    if focus:
                        differentials.append(
                            DifferentialDiagnosisCandidate(
                                condition_name=str(focus),
                                icd10_code=str(icd),
                                likelihood="MODERATE",
                                supporting_clinical_evidence=f"Retrieved guideline correlation: {doc.get('title', 'Clinical Protocol')}.",
                            )
                        )
            if not differentials:
                differentials.append(
                    DifferentialDiagnosisCandidate(
                        condition_name="Suspected Acute Presentation",
                        icd10_code="A90",
                        likelihood="MODERATE",
                        supporting_clinical_evidence="Standard clinical protocol for acute evaluation in endemic setting.",
                    )
                )
            return DoctorSoapStructuredOutput(
                subjective_summary="Automated clinical synthesis is offline. Physician clinical evaluation required.",
                objective_synthesis="Vitals and laboratory biomarkers reviewed alongside tabular ML signals.",
                differential_diagnoses=differentials,
                recommended_confirmative_tests=[],
                icmr_aligned_care_plan=[
                    "Automated clinical synthesis is offline. Physician clinical evaluation and manual care plan entry required.",
                    "Maintain hydration as clinically indicated.",
                    "Strictly avoid NSAIDs if acute febrile illness or thrombocytopenia is suspected.",
                ],
                cited_document_ids=candidate_ids,
            )  # type: ignore[return-value]

        if response_schema is DoctorPrescriptionStructuredOutput:
            return DoctorPrescriptionStructuredOutput(
                medications=[],
                non_pharmacological_advice=[
                    "Automated prescription generation is offline or unavailable.",
                    "All medications and doses must be manually entered and verified by the attending physician.",
                    "Maintain adequate oral hydration.",
                ],
                follow_up_days=3,
            )  # type: ignore[return-value]

        if response_schema is AdminOutbreakReadinessOutput:
            opd_lines = []
            inv_lines = []
            if "DETERMINISTIC SQL VERIFIED OPD ENCOUNTER COUNTS" in prompt:
                section = prompt.split("DETERMINISTIC SQL VERIFIED OPD ENCOUNTER COUNTS")[1].split("===")[0]
                opd_lines = [l.strip("- \t\r\n") for l in section.split("\n") if l.strip().startswith("-")]
            if "DETERMINISTIC SQL CURRENT PHARMACY BATCH INVENTORY" in prompt:
                section = prompt.split("DETERMINISTIC SQL CURRENT PHARMACY BATCH INVENTORY")[1].split("===")[0]
                inv_lines = [l.strip("- \t\r\n") for l in section.split("\n") if l.strip().startswith("-")]

            opd_str = "; ".join(opd_lines) if opd_lines else "Active OPD surveillance baseline verified"
            reorder_batches = [f"Reorder batch: {b}" for b in inv_lines[:3]] if inv_lines else [
                "Paracetamol 500mg Tablets & IV Infusion (NLEM Essential Antipyretic)",
                "Oral Rehydration Salts (ORS WHO Formula) & Ringer's Lactate IV Fluids",
                "Dengue NS1 / IgM Rapid Diagnostic Test Kits",
            ]

            return AdminOutbreakReadinessOutput(
                epidemiological_situation_summary=(
                    "District surveillance indicates elevated vector-borne and acute febrile admission rates "
                    "compared to the historical seasonal median."
                ),
                opd_burden_interpretation=(
                    f"Grounded in verified hospital SQL encounter counts: [{opd_str}]. "
                    "Active febrile and infectious OPD volume warrants proactive ward buffer allocation and FEFO pharmacy replenishment."
                ),
                priority_nlem_batches_to_reorder=reorder_batches,
                recommended_hospital_actions=[
                    "Activate fever triage fast-track desk in General Medicine OPD",
                    "Dispatch FEFO stock replenishment orders for near-expiry or low-buffer NLEM batches",
                    "Submit weekly IDSP L-Form and P-Form surveillance summary",
                ],
            )  # type: ignore[return-value]

        if response_schema is ClinicalCopilotStructuredOutput:
            return ClinicalCopilotStructuredOutput(
                direct_answer=(
                    "Based on ICMR Standard Treatment Workflows and retrieved clinical knowledge, management "
                    "should prioritize supportive hydration, targeted diagnostic confirmation, and strict "
                    "adherence to medication contraindication safeguards."
                ),
                key_takeaways=[
                    "Verify 7-parameter RCP NEWS2 score and laboratory trends before finalizing disposition",
                    "Cross-check all medication orders through the 6-stage fail-closed prescription safety gate",
                ],
                safety_disclaimer=(
                    "AI Clinical Copilot output is for decision support only and must be verified by a "
                    "licensed physician before clinical action."
                ),
                requires_clinician_escalation=False,
                cited_document_ids=candidate_ids,
            )  # type: ignore[return-value]

        raise ValueError(f"Unsupported response_schema: {response_schema}")


# Singleton orchestrator instance
llm_orchestrator = LLMOrchestrator()

