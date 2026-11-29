"""
backend/app/ai/rag_ranking.py
Isolated Hybrid RAG query normalization, coordinated focus-weighted FTS,
full-corpus dense retrieval, deduplication, and Reciprocal Rank Fusion (RRF).

Preserves all existing safety gates (`backend/app/safety/*`) and response schemas
(`RAGDocumentCandidate`, `HybridRAGSearchResponse`).
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

# (hinglish_phrase, clean_english_symptom_terms, backward_compatible_terms)
HINGLISH_CLINICAL_ENTRIES: List[Tuple[str, str, str]] = [
    ("saans lene mein takleef", "breathlessness dyspnea", "breathlessness dyspnea"),
    ("saans lene me takleef", "breathlessness dyspnea", "breathlessness dyspnea"),
    ("seene mein dard", "chest pain angina", "chest pain angina"),
    ("seene me dard", "chest pain angina", "chest pain angina"),
    ("chhati mein dard", "chest pain", "chest pain"),
    ("chhati me dard", "chest pain", "chest pain"),
    ("saans phoolna", "breathlessness dyspnea shortness of breath", "breathlessness dyspnea shortness of breath"),
    ("saans phulna", "breathlessness dyspnea shortness of breath", "breathlessness dyspnea shortness of breath"),
    ("peshab mein jalan", "burning urination dysuria urinary tract infection", "burning micturition dysuria urinary tract infection"),
    ("peshab me jalan", "burning urination dysuria urinary tract infection", "burning micturition dysuria urinary tract infection"),
    ("sugar ki bimari", "diabetes mellitus glucose", "diabetes mellitus glucose"),
    ("patla pakhana", "diarrhea watery stool dehydration", "diarrhea gastroenteritis"),
    ("khoon ki ultee", "vomiting blood hematemesis bleeding", "hemoptysis hematemesis bleeding"),
    ("khoon ki ulti", "vomiting blood hematemesis bleeding", "hemoptysis hematemesis bleeding"),
    ("jodo mein dard", "joint pain arthralgia", "joint pain arthralgia dengue arthritis"),
    ("jodo me dard", "joint pain arthralgia", "joint pain arthralgia dengue arthritis"),
    ("pet mein dard", "abdominal pain stomach pain", "abdominal pain stomach pain"),
    ("pet me dard", "abdominal pain stomach pain", "abdominal pain stomach pain"),
    ("ji machlana", "nausea vomiting", "nausea vomiting"),
    ("tej bukhar", "high fever pyrexia", "high fever pyrexia dengue malaria"),
    ("tez bukhar", "high fever pyrexia", "high fever pyrexia dengue malaria"),
    ("badan dard", "muscle pain myalgia body ache", "muscle pain myalgia body ache fever"),
    ("sir dard", "headache migraine", "headache migraine"),
    ("sar dard", "headache migraine", "headache migraine"),
    ("pet dard", "abdominal pain stomach pain", "abdominal pain stomach pain gastritis"),
    ("madhumeh", "diabetes mellitus hyperglycemia", "diabetes mellitus hyperglycemia"),
    ("bukhaar", "fever pyrexia", "fever pyrexia"),
    ("bukhar", "fever pyrexia", "fever pyrexia"),
    ("peeliya", "jaundice hepatitis hyperbilirubinemia yellow eyes", "jaundice hepatitis hyperbilirubinemia yellow eyes"),
    ("piliya", "jaundice hepatitis", "jaundice hepatitis"),
    ("kamzori", "fatigue weakness lethargy", "fatigue weakness lethargy anemia"),
    ("chakkar", "dizziness vertigo syncope", "dizziness vertigo syncope"),
    ("khansi", "cough", "cough bronchitis pneumonia tuberculosis"),
    ("balgam", "sputum phlegm cough", "sputum phlegm cough"),
    ("khujli", "itching pruritus skin rash", "itching pruritus skin rash allergy"),
    ("chakte", "skin rash", "skin rash maculopapular dengue"),
    ("thakan", "fatigue lethargy malaise", "fatigue lethargy malaise"),
    ("ultee", "vomiting emesis nausea", "vomiting emesis nausea"),
    ("ulti", "vomiting emesis nausea", "vomiting emesis nausea"),
    ("daad", "fungal infection ringworm skin rash", "fungal infection ringworm tinea skin rash"),
    ("dast", "diarrhea dehydration", "diarrhea gastroenteritis dehydration"),
]

# Precompile longest-first word-boundary matchers
_SORTED_HINGLISH_ENTRIES = sorted(
    HINGLISH_CLINICAL_ENTRIES, key=lambda item: len(item[0]), reverse=True
)
_HINGLISH_PATTERNS: List[Tuple[str, str, str, re.Pattern[str]]] = [
    (
        phrase,
        clean_en,
        compat_en,
        re.compile(rf"\b{re.escape(phrase)}\b", re.IGNORECASE),
    )
    for phrase, clean_en, compat_en in _SORTED_HINGLISH_ENTRIES
]

# Factual colloquial/regional symptom phrase -> canonical clinical term for BOTH dense & lexical
_SHARED_CLINICAL_PHRASE_SYNONYMS: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bloose\s+motions?\b", re.IGNORECASE), "diarrhea"),
    (re.compile(r"\bwatery\s+stools?\b", re.IGNORECASE), "diarrhea"),
]

# Factual UK / India -> US clinical lexical spelling/INN synonyms (MedQuAD uses US spellings)
_UK_TO_US_LEXICAL_SYNONYMS: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bparacetamol\b", re.IGNORECASE), "acetaminophen"),
    (re.compile(r"\bdiarrhoea\b", re.IGNORECASE), "diarrhea"),
    (re.compile(r"\banaemia\b", re.IGNORECASE), "anemia"),
    (re.compile(r"\boedema\b", re.IGNORECASE), "edema"),
    (re.compile(r"\bhaemorrhage\b", re.IGNORECASE), "hemorrhage"),
    (re.compile(r"\bleukaemia\b", re.IGNORECASE), "leukemia"),
    (re.compile(r"\bpaediatric\b", re.IGNORECASE), "pediatric"),
    (re.compile(r"\boesophagus\b", re.IGNORECASE), "esophagus"),
]

_HINGLISH_CONNECTORS: Set[str] = {
    "mujhe", "mera", "meri", "mere", "hai", "hain", "ho", "raha", "rahi", "rahe",
    "bohot", "bahut", "aur", "se", "me", "mein", "ko", "ka", "ki", "ke", "din",
    "lakshan", "takleef",
}

_BASE_STOPWORDS: Set[str] = {
    "the", "and", "for", "with", "from", "that", "this", "have", "has", "had",
    "what", "when", "where", "which", "who", "how", "why", "are", "was", "were",
    "been", "being", "into", "about", "after", "before", "since", "days", "day",
    "patient", "doctor", "please", "tell", "does", "can", "will", "not", "very",
    "some", "more", "most", "also", "could", "would", "should", "feel", "feeling",
    "having", "of", "in", "on", "to", "at", "by", "is", "it", "or", "as", "an",
    "be", "no", "if", "so",
} | _HINGLISH_CONNECTORS

# Clinical / query generics excluded ONLY during Pass-2 OR-backoff term selection
_OR_BACKOFF_STOPWORDS: Set[str] = _BASE_STOPWORDS | {
    "therapy", "management", "treatment", "treatments", "symptom", "symptoms",
    "oral", "acute", "chronic", "high", "low", "mild", "severe", "disease",
    "diseases", "condition", "conditions", "disorder", "disorders", "syndrome",
    "cause", "causes", "risk", "prevent", "prevention", "diagnosis", "diagnose",
    "medication", "medications", "medicine", "medicines", "drug", "drugs",
    "general", "related", "associated", "common", "possible", "care",
}

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]+")
_APOSTROPHE_SUFFIX_RE = re.compile(r"['’](?:s|t|d|m|re|ve|ll)\b", re.IGNORECASE)
_CLINICAL_SINGLE_CHAR_TOKENS: Set[str] = {"b", "c", "d", "e", "k", "q"}
_WORD_TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")
_SAFE_TS_TOKEN_RE = re.compile(r"^[a-z0-9]+$")


def sanitize_query_text(raw_query: Optional[str]) -> str:
    """Strips NUL bytes and ASCII control characters, replacing them with spaces."""
    if not raw_query:
        return ""
    return _CONTROL_CHARS_RE.sub(" ", raw_query)


def _is_valid_ts_term(tok: str) -> bool:
    if not _SAFE_TS_TOKEN_RE.match(tok) or tok.isdigit():
        return False
    return len(tok) >= 2 or tok in _CLINICAL_SINGLE_CHAR_TOKENS


def _apply_shared_clinical_synonyms(text_in: str) -> str:
    out = text_in
    for pat, target in _SHARED_CLINICAL_PHRASE_SYNONYMS:
        out = pat.sub(target, out)
    return out


@dataclass(frozen=True)
class QueryPlan:
    raw_query: str
    compat_normalized_query: str
    dense_query: str
    lexical_query: str
    matched_hinglish_terms: List[str]
    backoff_terms: List[str]
    or_backoff_query: str


def _apply_uk_to_us_lexical_synonyms(text_in: str) -> str:
    out = text_in
    for pat, us_term in _UK_TO_US_LEXICAL_SYNONYMS:
        out = pat.sub(us_term, out)
    return out


def _dedupe_whitespace(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def normalize_hinglish_query(raw_query: str) -> Tuple[str, List[str]]:
    """
    Backward-compatible Hinglish normalization returning `(compat_normalized_query, matched_terms)`
    using longest-first word-boundary matching.
    """
    plan = build_query_plan(raw_query)
    return plan.compat_normalized_query, plan.matched_hinglish_terms


def extract_or_backoff_terms(query_text: str, max_terms: int = 12) -> List[str]:
    """
    Extracts sanitized, distinct clinical terms for Pass-2 OR-backoff `to_tsquery`.
    Excludes `_OR_BACKOFF_STOPWORDS`. If all tokens are stopwords, falls back to
    non-empty sanitized query tokens (never fabricating synthetic words like 'fever').
    """
    sanitized_input = _APOSTROPHE_SUFFIX_RE.sub("", sanitize_query_text(query_text).lower())
    raw_tokens = _WORD_TOKEN_RE.findall(sanitized_input)
    clean_tokens: List[str] = []
    for tok in raw_tokens:
        sanitized = re.sub(r"[^a-z0-9]", "", tok)
        if _is_valid_ts_term(sanitized):
            clean_tokens.append(sanitized)

    keywords: List[str] = []
    seen: Set[str] = set()
    for tok in clean_tokens:
        if tok not in _OR_BACKOFF_STOPWORDS and tok not in seen:
            seen.add(tok)
            keywords.append(tok)
        if len(keywords) >= max_terms:
            break

    if not keywords:
        fallback_seen: Set[str] = set()
        for tok in clean_tokens:
            if tok not in _BASE_STOPWORDS and tok not in fallback_seen:
                fallback_seen.add(tok)
                keywords.append(tok)
            if len(keywords) >= max_terms:
                break

    if not keywords:
        fallback_seen2: Set[str] = set()
        for tok in clean_tokens:
            if tok not in fallback_seen2:
                fallback_seen2.add(tok)
                keywords.append(tok)
            if len(keywords) >= max_terms:
                break

    return keywords


def build_or_backoff_tsquery(query_text: str, max_terms: int = 12) -> str:
    terms = extract_or_backoff_terms(query_text, max_terms=max_terms)
    return " | ".join(terms)


def build_query_plan(raw_query: str) -> QueryPlan:
    cleaned_raw = sanitize_query_text(raw_query)
    if not cleaned_raw or not cleaned_raw.strip() or not re.search(r"[a-zA-Z0-9]", cleaned_raw):
        return QueryPlan(
            raw_query=cleaned_raw,
            compat_normalized_query="",
            dense_query="",
            lexical_query="",
            matched_hinglish_terms=[],
            backoff_terms=[],
            or_backoff_query="",
        )

    stripped = _dedupe_whitespace(cleaned_raw)
    lower_q = stripped.lower()

    # Match longest-first word-boundary phrases without overlapping double-matches
    matched_spans: List[Tuple[int, int, str, str, str]] = []
    occupied: List[Tuple[int, int]] = []

    for phrase, clean_en, compat_en, pat in _HINGLISH_PATTERNS:
        for m in pat.finditer(lower_q):
            start, end = m.span()
            if any(not (end <= o_start or start >= o_end) for o_start, o_end in occupied):
                continue
            occupied.append((start, end))
            matched_spans.append((start, end, phrase, clean_en, compat_en))

    matched_spans.sort(key=lambda item: item[0])
    matched_terms = [item[2] for item in matched_spans]

    if matched_spans:
        compat_expansions = [item[4] for item in matched_spans]
        compat_normalized = _dedupe_whitespace(f"{stripped} {' '.join(compat_expansions)}")

        # Build clean English translation by replacing matched Hinglish spans in-place
        parts: List[str] = []
        cursor = 0
        for start, end, _phrase, clean_en, _compat_en in matched_spans:
            if start > cursor:
                parts.append(stripped[cursor:start])
            parts.append(f" {clean_en} ")
            cursor = end
        if cursor < len(stripped):
            parts.append(stripped[cursor:])
        replaced_text = "".join(parts)

        # Remove leftover Hinglish connector particles from English lexical/dense forms
        cleaned_tokens = [
            tok for tok in re.split(r"(\W+)", replaced_text)
            if tok.lower() not in _HINGLISH_CONNECTORS
        ]
        clean_english = _dedupe_whitespace("".join(cleaned_tokens))
        if not clean_english:
            clean_english = _dedupe_whitespace(" ".join(item[3] for item in matched_spans))

        shared_english = _dedupe_whitespace(_apply_shared_clinical_synonyms(clean_english))
        dense_query = shared_english
        lexical_query = _dedupe_whitespace(_apply_uk_to_us_lexical_synonyms(shared_english))
    else:
        compat_normalized = stripped
        shared_english = _dedupe_whitespace(_apply_shared_clinical_synonyms(stripped))
        dense_query = shared_english
        lexical_query = _dedupe_whitespace(_apply_uk_to_us_lexical_synonyms(shared_english))

    backoff_terms = extract_or_backoff_terms(lexical_query, max_terms=12)
    or_backoff_query = " | ".join(backoff_terms)

    return QueryPlan(
        raw_query=cleaned_raw,
        compat_normalized_query=compat_normalized,
        dense_query=dense_query,
        lexical_query=lexical_query,
        matched_hinglish_terms=matched_terms,
        backoff_terms=backoff_terms,
        or_backoff_query=or_backoff_query,
    )


async def fetch_lexical_candidates(
    session: AsyncSession,
    plan: QueryPlan,
    lexical_limit: int = 60,
) -> Tuple[List[Dict[str, Any]], bool]:
    """
    Executes Pass-1 (`websearch_to_tsquery` with focus-weighted + length-normalized rank)
    and Pass-2 (distinct-term coordinated + focus-weighted OR-backoff) when Pass 1 < 5 rows.
    Pass-1 exact-AND scores are bounded in [0.75, 1.00] and Pass-2 partial-OR scores in
    (0.0, 0.70] so Pass-1 exact matches always outrank Pass-2 partial matches.
    Raises SQL/DB exceptions to caller (never swallows DB failures).
    """
    rows: List[Dict[str, Any]] = []
    used_or_backoff = False
    lim = max(1, int(lexical_limit))

    # Pass 1: Precision search with websearch_to_tsquery
    if plan.lexical_query:
        pass1_sql = text(
            """
            WITH p1 AS (
                SELECT
                    id,
                    document_id,
                    source,
                    focus,
                    question_type,
                    question,
                    answer,
                    ts_rank_cd(
                        setweight(to_tsvector('english', coalesce(focus, '')), 'A') ||
                        setweight(to_tsvector('english', coalesce(question, '')), 'B') ||
                        setweight(tsv, 'D'),
                        websearch_to_tsquery('english', :q),
                        33
                    ) AS rank_weighted,
                    CASE
                        WHEN to_tsvector('english', coalesce(focus, '')) @@ websearch_to_tsquery('english', :q)
                        THEN 1.0
                        ELSE 0.0
                    END AS focus_exact
                FROM ai.clinical_knowledge_base
                WHERE tsv @@ websearch_to_tsquery('english', :q)
            )
            SELECT
                id,
                document_id,
                source,
                focus,
                question_type,
                question,
                answer,
                (
                    0.75
                    + 0.15 * focus_exact
                    + 0.10 * ((10.0 * rank_weighted) / (1.0 + 10.0 * rank_weighted))
                ) AS lex_score
            FROM p1
            ORDER BY lex_score DESC
            LIMIT :lim
            """
        )
        res1 = await session.execute(pass1_sql, {"q": plan.lexical_query, "lim": lim})
        for r in res1.mappings().all():
            rows.append({**dict(r), "stage": "pass1_websearch"})

    # Pass 2: Distinct-term coordinated + focus-weighted OR-backoff
    if len(rows) < 5 and plan.backoff_terms:
        filtered_terms = [t for t in plan.backoff_terms if _is_valid_ts_term(t)]
        if filtered_terms:
            used_or_backoff = True
            n_terms = float(len(filtered_terms))
            params: Dict[str, Any] = {
                "or_q": " | ".join(filtered_terms),
                "lim": lim,
                "n_terms": n_terms,
            }
            distinct_parts: List[str] = []
            focus_parts: List[str] = []
            question_parts: List[str] = []
            for idx, term in enumerate(filtered_terms):
                pkey = f"t_{idx}"
                params[pkey] = term
                distinct_parts.append(
                    f"(CASE WHEN tsv @@ to_tsquery('english', :{pkey}) THEN 1 ELSE 0 END)"
                )
                focus_parts.append(
                    f"(CASE WHEN to_tsvector('english', coalesce(focus, '')) @@ to_tsquery('english', :{pkey}) THEN 1 ELSE 0 END)"
                )
                question_parts.append(
                    f"(CASE WHEN to_tsvector('english', coalesce(question, '')) @@ to_tsquery('english', :{pkey}) THEN 1 ELSE 0 END)"
                )

            distinct_expr = " + ".join(distinct_parts)
            focus_expr = " + ".join(focus_parts)
            question_expr = " + ".join(question_parts)

            pass2_sql = text(
                f"""
                WITH scored AS (
                    SELECT
                        id,
                        document_id,
                        source,
                        focus,
                        question_type,
                        question,
                        answer,
                        ({distinct_expr}) AS distinct_hits,
                        ({focus_expr}) AS focus_hits,
                        ({question_expr}) AS question_hits,
                        ts_rank_cd(tsv, to_tsquery('english', :or_q), 33) AS rank33
                    FROM ai.clinical_knowledge_base
                    WHERE tsv @@ to_tsquery('english', :or_q)
                )
                SELECT
                    id,
                    document_id,
                    source,
                    focus,
                    question_type,
                    question,
                    answer,
                    (
                        0.70 * (
                            0.50 * (distinct_hits::double precision / :n_terms)
                            + 0.30 * (focus_hits::double precision / :n_terms)
                            + 0.10 * (question_hits::double precision / :n_terms)
                            + 0.10 * (rank33 / (1.0 + rank33))
                        )
                    ) AS lex_score
                FROM scored
                ORDER BY distinct_hits DESC, focus_hits DESC, lex_score DESC
                LIMIT :lim
                """
            )
            res2 = await session.execute(pass2_sql, params)
            seen_ids = {str(r["id"]) for r in rows}
            for r in res2.mappings().all():
                rid = str(r["id"])
                if rid not in seen_ids:
                    seen_ids.add(rid)
                    rows.append({**dict(r), "stage": "pass2_or_backoff"})
                    if len(rows) >= lim:
                        break

    return rows, used_or_backoff


async def fetch_dense_candidates(
    session: AsyncSession,
    query_vec: np.ndarray,
    embedding_matrix: np.ndarray,
    get_uuid_by_index: Callable[[int], str],
    existing_ids: Set[str],
    dense_limit: int = 60,
) -> Tuple[List[Dict[str, Any]], Dict[str, float]]:
    """
    Computes exact full-corpus cosine similarity `embedding_matrix @ query_vec`,
    selects the top-`dense_limit` rows, and hydrates any rows not already present
    in `existing_ids` from PostgreSQL `ai.clinical_knowledge_base`.
    """
    n_docs = embedding_matrix.shape[0]
    if n_docs == 0:
        return [], {}

    all_dots = np.asarray(embedding_matrix @ query_vec, dtype=np.float32)
    k = min(max(1, int(dense_limit)), n_docs)
    if k < n_docs:
        top_unsorted = np.argpartition(all_dots, -k)[-k:]
        top_indices = top_unsorted[np.argsort(all_dots[top_unsorted])[::-1]]
    else:
        top_indices = np.argsort(all_dots)[::-1]

    dense_dot_by_uuid: Dict[str, float] = {}
    missing_uuids: List[str] = []

    for idx in top_indices:
        uuid_str = get_uuid_by_index(int(idx)).strip().lower()
        score = float(all_dots[int(idx)])
        dense_dot_by_uuid[uuid_str] = score
        if uuid_str not in existing_ids:
            missing_uuids.append(uuid_str)

    hydrated_rows: List[Dict[str, Any]] = []
    if missing_uuids:
        hydrate_sql = text(
            """
            SELECT
                id,
                document_id,
                source,
                focus,
                question_type,
                question,
                answer
            FROM ai.clinical_knowledge_base
            WHERE id::text = ANY(:ids)
            """
        )
        res = await session.execute(hydrate_sql, {"ids": missing_uuids})
        by_id = {str(r["id"]).strip().lower(): dict(r) for r in res.mappings().all()}
        for uid in missing_uuids:
            row = by_id.get(uid)
            if row is not None:
                hydrated_rows.append(
                    {
                        **row,
                        "lex_score": 0.0,
                        "stage": "dense_global",
                    }
                )

    return hydrated_rows, dense_dot_by_uuid


def fuse_and_rank_candidates(
    lexical_rows: Sequence[Dict[str, Any]],
    dense_rows: Sequence[Dict[str, Any]],
    dense_top_uuids: Set[str],
    get_candidate_embedding: Callable[[str], np.ndarray],
    query_vec: np.ndarray,
    top_k: int = 5,
    rrf_k: float = 60.0,
    w_lex: float = 1.0,
    w_vec: float = 1.5,
) -> List[Dict[str, Any]]:
    """
    Unions lexical and dense candidates, computes exact `vector_dot_score`
    via `get_candidate_embedding()` (fail-closed on unmapped UUIDs), deduplicates
    exact duplicate `(focus, question)` entries, and fuses rankings using
    Reciprocal Rank Fusion (RRF) with semantic tie-breaking.
    """
    if int(top_k) <= 0:
        return []

    merged_by_id: Dict[str, Dict[str, Any]] = {}

    for r in lexical_rows:
        uid = str(r.get("id") or "").strip().lower()
        if not uid:
            continue
        stage = str(r.get("stage") or "pass1_websearch")
        if uid in dense_top_uuids:
            stage = f"{stage}+dense"
        merged_by_id[uid] = {**r, "id": str(r.get("id")), "stage": stage}

    for r in dense_rows:
        uid = str(r.get("id") or "").strip().lower()
        if not uid or uid in merged_by_id:
            continue
        merged_by_id[uid] = {**r, "id": str(r.get("id"))}

    if not merged_by_id:
        return []

    # Exact dot product for every candidate (raises RAGMappingError fail-closed if unmapped)
    candidates: List[Dict[str, Any]] = []
    for uid, r in merged_by_id.items():
        cand_vec = get_candidate_embedding(uid)
        dot_score = float(np.dot(query_vec, cand_vec))
        lex_score = float(r.get("lex_score") or 0.0)
        candidates.append(
            {
                **r,
                "lex_score": lex_score,
                "dot_score": dot_score,
            }
        )

    # Deduplicate identical (focus, question) rows in the KB (keep strongest pass1/dense/lex entry)
    deduped_by_fq: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for c in candidates:
        fq_key = (
            str(c.get("focus") or "").strip().lower(),
            str(c.get("question") or "").strip().lower(),
        )
        prev = deduped_by_fq.get(fq_key)
        c_key = (
            1 if str(c.get("stage") or "").startswith("pass1_websearch") else 0,
            c["dot_score"],
            c["lex_score"],
        )
        prev_key = (
            (
                1 if str(prev.get("stage") or "").startswith("pass1_websearch") else 0,
                prev["dot_score"],
                prev["lex_score"],
            )
            if prev is not None
            else None
        )
        if prev_key is None or c_key > prev_key:
            deduped_by_fq[fq_key] = c

    deduped = list(deduped_by_fq.values())

    # Assign 1-based lexical ranks (Pass-1 exact-AND tier always ahead of Pass-2 partial-OR) and dense ranks
    lex_ranked = sorted(
        [c for c in deduped if c["lex_score"] > 0.0],
        key=lambda c: (
            1 if str(c.get("stage") or "").startswith("pass1_websearch") else 0,
            c["lex_score"],
            c["dot_score"],
        ),
        reverse=True,
    )
    lex_rank_by_id = {str(c["id"]).lower(): rank for rank, c in enumerate(lex_ranked, start=1)}

    vec_ranked = sorted(
        deduped,
        key=lambda c: (
            c["dot_score"],
            1 if str(c.get("stage") or "").startswith("pass1_websearch") else 0,
            c["lex_score"],
        ),
        reverse=True,
    )
    vec_rank_by_id = {str(c["id"]).lower(): rank for rank, c in enumerate(vec_ranked, start=1)}

    max_rrf = (w_lex + w_vec) / (rrf_k + 1.0)
    for c in deduped:
        cid = str(c["id"]).lower()
        r_lex = lex_rank_by_id.get(cid)
        r_vec = vec_rank_by_id[cid]

        rrf_val = (w_vec / (rrf_k + r_vec)) + (w_lex / (rrf_k + r_lex) if r_lex is not None else 0.0)
        rrf_norm = rrf_val / max_rrf
        calibrated_hybrid = 0.85 * rrf_norm + 0.15 * max(0.0, c["dot_score"])
        c["hybrid_score"] = round(float(calibrated_hybrid), 4)

    deduped.sort(
        key=lambda c: (c["hybrid_score"], c["dot_score"], c["lex_score"]),
        reverse=True,
    )
    return deduped[: int(top_k)]
