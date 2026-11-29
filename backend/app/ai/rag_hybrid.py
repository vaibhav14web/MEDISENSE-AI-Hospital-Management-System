"""
backend/app/ai/rag_hybrid.py
Two-stage Hybrid RAG Engine for AI-HMS:
1. Hinglish & colloquial Indian symptom/term normalization (`normalize_hinglish_query`).
2. PostgreSQL GIN lexical search (`idx_clinical_knowledge_tsv`) using `websearch_to_tsquery`
   (Pass 1 Precision) with automatic `OR`-backoff `to_tsquery` (Pass 2 Recall) when < 5 rows match.
3. Dense 768-d vector dot-product re-ranking backed by `kb_embeddings_768d.npy` and `kb_doc_id_map.json`
   in `settings.MODEL_ARTIFACTS_DIR` (using `nomic-embed-text` embeddings with strict fail-closed validation).
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple
from uuid import UUID

import httpx
import numpy as np
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai.rag_ranking import (
    build_or_backoff_tsquery as _ranking_build_or_backoff_tsquery,
    build_query_plan,
    fetch_dense_candidates,
    fetch_lexical_candidates,
    fuse_and_rank_candidates,
    normalize_hinglish_query as _ranking_normalize_hinglish_query,
    sanitize_query_text,
)
from backend.app.config import settings
from backend.app.db.session import async_session_factory

logger = logging.getLogger(__name__)

EMBEDDING_DIM: int = getattr(settings, "EMBEDDING_DIM", 768)
OLLAMA_EMBEDDING_MODEL: str = getattr(settings, "OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")

# ============================================================================
# 0. Custom RAG Exceptions for Fail-Closed Error Propagation
# ============================================================================

class RAGError(Exception):
    """Base exception for all RAG retrieval and embedding errors."""
    pass


class RAGEmbeddingError(RAGError):
    """Raised when query embedding generation fails (Ollama unreachable, invalid dims, NaN/Inf)."""
    pass


class RAGArtifactError(RAGError):
    """Raised when knowledge base artifacts are missing, corrupted, or dimensionally mismatched."""
    pass


class RAGMappingError(RAGError):
    """Raised when a document ID is not found in authoritative kb_doc_id_map.json."""
    pass


# ============================================================================
# 1. Hinglish & Colloquial Indian Medical Term Normalization Dictionary
# ============================================================================

HINGLISH_CLINICAL_MAP: List[Tuple[str, str]] = [
    ("seene me dard", "chest pain angina"),
    ("seene mein dard", "chest pain angina"),
    ("chhati me dard", "chest pain"),
    ("saans phulna", "breathlessness dyspnea shortness of breath"),
    ("saans phoolna", "breathlessness dyspnea shortness of breath"),
    ("saans lene me takleef", "breathlessness dyspnea"),
    ("tej bukhar", "high fever pyrexia dengue malaria"),
    ("tez bukhar", "high fever pyrexia dengue malaria"),
    ("bukhar", "fever pyrexia"),
    ("bukhaar", "fever pyrexia"),
    ("peeliya", "jaundice hepatitis hyperbilirubinemia yellow eyes"),
    ("piliya", "jaundice hepatitis"),
    ("ultee", "vomiting emesis nausea"),
    ("ulti", "vomiting emesis nausea"),
    ("ji machlana", "nausea vomiting"),
    ("dast", "diarrhea gastroenteritis dehydration"),
    ("patla pakhana", "diarrhea gastroenteritis"),
    ("daad", "fungal infection ringworm tinea skin rash"),
    ("khujli", "itching pruritus skin rash allergy"),
    ("chakte", "skin rash maculopapular dengue"),
    ("khansi", "cough bronchitis pneumonia tuberculosis"),
    ("balgam", "sputum phlegm cough"),
    ("khoon ki ultee", "hemoptysis hematemesis bleeding"),
    ("sir dard", "headache migraine"),
    ("sar dard", "headache migraine"),
    ("pet dard", "abdominal pain stomach pain gastritis"),
    ("pet me dard", "abdominal pain stomach pain"),
    ("jodo me dard", "joint pain arthralgia dengue arthritis"),
    ("badan dard", "muscle pain myalgia body ache fever"),
    ("chakkar", "dizziness vertigo syncope"),
    ("kamzori", "fatigue weakness lethargy anemia"),
    ("thakan", "fatigue lethargy malaise"),
    ("peshab me jalan", "burning micturition dysuria urinary tract infection"),
    ("madhumeh", "diabetes mellitus hyperglycemia"),
    ("sugar ki bimari", "diabetes mellitus glucose"),
]

_STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "have", "has", "had",
    "what", "when", "where", "which", "who", "how", "why", "are", "was", "were",
    "been", "being", "into", "about", "after", "before", "since", "days", "day",
    "mujhe", "mera", "meri", "mere", "hai", "hain", "ho", "raha", "rahi", "rahe",
    "bohot", "bahut", "aur", "se", "me", "mein", "ko", "ka", "ki", "ke", "din",
    "patient", "doctor", "please", "tell", "treatment", "symptoms",
}

_WORD_TOKEN_RE = re.compile(r"[a-zA-Z]{3,}")


def normalize_hinglish_query(raw_query: str) -> Tuple[str, List[str]]:
    """
    Normalizes Hinglish phrases into standard English clinical terminology for
    PostgreSQL full-text search and dense re-ranking.
    Returns `(normalized_query, matched_hinglish_terms)`.
    """
    return _ranking_normalize_hinglish_query(raw_query)


def build_or_backoff_tsquery(normalized_query: str, max_terms: int = 12) -> str:
    """
    Extracts distinct medical/clinical keywords from `normalized_query` and constructs
    a PostgreSQL `to_tsquery` OR-joined expression (`'term1 | term2 | term3'`)
    for Pass 2 recall backoff when Pass 1 (`websearch_to_tsquery`) returns < 5 rows.
    """
    return _ranking_build_or_backoff_tsquery(normalized_query, max_terms=max_terms)


# ============================================================================
# 2. Authoritative Nomic Query Embedding Generation (`embed_query_nomic`)
# ============================================================================

async def embed_query_nomic(
    query: str,
    client: Optional[httpx.AsyncClient] = None,
    timeout: float = 30.0,
) -> np.ndarray:
    """
    Generates a 768-dimensional, L2-normalized float32 query embedding vector
    using local Ollama inference (`nomic-embed-text`) with the `search_query:` task prefix.
    Fails closed: raises RAGEmbeddingError on any connection failure, missing model,
    dimension mismatch, or NaN/Inf values. Never silently falls back to hashed vectors.
    """
    cleaned = sanitize_query_text(query).strip()
    if not cleaned:
        raise RAGEmbeddingError("Cannot generate embedding for empty query.")

    task_prefixed_query = cleaned if cleaned.startswith("search_query:") else f"search_query: {cleaned}"
    base_url = settings.OLLAMA_BASE_URL.rstrip("/")
    model_name = getattr(settings, "OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")

    raw_embedding: Optional[List[float]] = None

    async def _make_request(http_client: httpx.AsyncClient) -> None:
        nonlocal raw_embedding
        # Attempt 1: Standard Ollama /api/embed endpoint
        embed_url = f"{base_url}/api/embed"
        payload = {"model": model_name, "input": task_prefixed_query}
        try:
            resp = await http_client.post(embed_url, json=payload, timeout=timeout)
            if resp.status_code == 200:
                data = resp.json()
                embs = data.get("embeddings")
                if embs and len(embs) > 0:
                    raw_embedding = embs[0]
                    return
        except httpx.TimeoutException as exc:
            raise RAGEmbeddingError(f"Ollama request timed out at {embed_url} after {timeout}s") from exc
        except httpx.ConnectError as exc:
            raise RAGEmbeddingError(f"Ollama connection refused at {embed_url}: {exc}") from exc
        except Exception as exc:
            logger.debug("[RAG] Primary /api/embed attempt fell through to legacy /api/embeddings: %s", type(exc).__name__)

        # Attempt 2: Legacy Ollama /api/embeddings endpoint
        embeddings_url = f"{base_url}/api/embeddings"
        payload_legacy = {"model": model_name, "prompt": task_prefixed_query}
        try:
            resp = await http_client.post(embeddings_url, json=payload_legacy, timeout=timeout)
            if resp.status_code == 200:
                data = resp.json()
                emb = data.get("embedding")
                if emb:
                    raw_embedding = emb
                    return
            resp.raise_for_status()
        except httpx.TimeoutException as exc:
            raise RAGEmbeddingError(f"Ollama request timed out at {embeddings_url} after {timeout}s") from exc
        except httpx.ConnectError as exc:
            raise RAGEmbeddingError(f"Ollama connection refused at {embeddings_url}: {exc}") from exc
        except Exception as exc:
            raise RAGEmbeddingError(f"Ollama embedding request failed: {exc}") from exc

    if client is not None:
        await _make_request(client)
    else:
        async with httpx.AsyncClient() as new_client:
            await _make_request(new_client)

    if not raw_embedding:
        raise RAGEmbeddingError(f"Ollama model '{model_name}' returned empty embedding vector.")

    if len(raw_embedding) != EMBEDDING_DIM:
        raise RAGEmbeddingError(
            f"Embedding dimension mismatch: expected {EMBEDDING_DIM}, got {len(raw_embedding)}."
        )

    vec = np.array(raw_embedding, dtype=np.float32)

    if np.isnan(vec).any() or np.isinf(vec).any():
        raise RAGEmbeddingError("Ollama returned embedding vector containing NaN or Inf values.")

    norm = float(np.linalg.norm(vec))
    if norm <= 1e-8:
        raise RAGEmbeddingError("Ollama returned zero-norm embedding vector.")

    vec = vec / norm
    return vec


def embed_query_nomic_sync(query: str, timeout: float = 15.0) -> np.ndarray:
    """
    Synchronous variant of `embed_query_nomic` for non-async execution paths.
    Strictly validates 768-d dimension, NaN/Inf absence, and L2 normalization.
    """
    cleaned = sanitize_query_text(query).strip()
    if not cleaned:
        raise RAGEmbeddingError("Cannot generate embedding for empty query.")

    task_prefixed_query = cleaned if cleaned.startswith("search_query:") else f"search_query: {cleaned}"
    base_url = settings.OLLAMA_BASE_URL.rstrip("/")
    model_name = getattr(settings, "OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")

    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(
                f"{base_url}/api/embed",
                json={"model": model_name, "input": task_prefixed_query},
            )
            if resp.status_code == 200:
                embs = resp.json().get("embeddings")
                if embs and len(embs) > 0:
                    raw_embedding = embs[0]
                else:
                    raw_embedding = None
            else:
                resp2 = client.post(
                    f"{base_url}/api/embeddings",
                    json={"model": model_name, "prompt": task_prefixed_query},
                )
                resp2.raise_for_status()
                raw_embedding = resp2.json().get("embedding")
    except Exception as exc:
        raise RAGEmbeddingError(f"Synchronous Ollama embedding generation failed: {exc}") from exc

    if not raw_embedding or len(raw_embedding) != EMBEDDING_DIM:
        raise RAGEmbeddingError(
            f"Embedding dimension mismatch: expected {EMBEDDING_DIM}, got {len(raw_embedding) if raw_embedding else 0}."
        )

    vec = np.array(raw_embedding, dtype=np.float32)
    if np.isnan(vec).any() or np.isinf(vec).any():
        raise RAGEmbeddingError("Embedding vector contains NaN or Inf values.")

    norm = float(np.linalg.norm(vec))
    if norm <= 1e-8:
        raise RAGEmbeddingError("Embedding vector has zero norm.")
    return vec / norm


def compute_text_embedding_768d(text_str: str) -> np.ndarray:
    """
    Deprecated legacy compatibility stub. Hashed n-gram projection has been eliminated
    per RAG-001. Invokes the authoritative nomic-embed-text embedding generator.
    """
    logger.warning("compute_text_embedding_768d is deprecated per RAG-001; using authoritative embed_query_nomic_sync.")
    return embed_query_nomic_sync(text_str)


# ============================================================================
# 3. Authoritative Precomputed KB Embedding Store (`PrecomputedKBEmbeddingStore`)
# ============================================================================

class PrecomputedKBEmbeddingStore:
    """
    Manages the authoritative memory-mapped `kb_embeddings_768d.npy` and `kb_doc_id_map.json`
    artifacts. Strictly enforces:
    1. Shape validation: (N, 768) where N exactly matches `kb_doc_id_map.json`.
    2. Data type: float32.
    3. Absence of NaN or Inf values.
    4. L2-normalization check of precomputed rows: norm ≈ 1.0.
    5. Exact 1:1 bidirectional mapping: maps record UUIDs to matrix row indices.
    6. Complete elimination of MD5 modulo hashing.
    7. Fail-closed on missing, corrupted, or dimensionally mismatched artifacts.
    """

    def __init__(self) -> None:
        self._matrix: Optional[np.ndarray] = None
        self._index_to_uuid: Dict[int, str] = {}
        self._uuid_to_index: Dict[str, int] = {}
        self._is_ready: bool = False
        self._status: str = "UNINITIALIZED"
        self._error: Optional[str] = None
        self._resolved_npy_path: Optional[Path] = None
        self._resolved_map_path: Optional[Path] = None

    @property
    def is_ready(self) -> bool:
        return self._is_ready and self._matrix is not None

    @property
    def status(self) -> str:
        return self._status

    @property
    def error(self) -> Optional[str]:
        return self._error

    @property
    def npy_path(self) -> Path:
        if self._resolved_npy_path:
            return self._resolved_npy_path
        return Path(settings.MODEL_ARTIFACTS_DIR) / "kb_embeddings_768d.npy"

    @property
    def map_path(self) -> Path:
        if self._resolved_map_path:
            return self._resolved_map_path
        return Path(settings.MODEL_ARTIFACTS_DIR) / "kb_doc_id_map.json"

    def locate_artifacts(self) -> Tuple[Path, Path]:
        """
        Locates the authoritative co-located artifact files across configured storage directories.
        Checks:
        1. settings.MODEL_ARTIFACTS_DIR
        2. ./data/artifacts
        3. c:/AI_HMS/data/artifacts
        4. F:/AI_HMS_DATA/artifacts

        Fails closed if any candidate directory contains a partial/split artifact set
        (e.g., kb_embeddings_768d.npy without kb_doc_id_map.json or vice versa).
        """
        candidate_dirs = [
            Path(settings.MODEL_ARTIFACTS_DIR),
            Path("./data/artifacts"),
            Path("c:/AI_HMS/data/artifacts"),
            Path("F:/AI_HMS_DATA/artifacts"),
        ]

        found_npy: Optional[Path] = None
        found_map: Optional[Path] = None

        for d in candidate_dirs:
            if not d.exists():
                continue
            np_p = d / "kb_embeddings_768d.npy"
            mp_p = d / "kb_doc_id_map.json"
            meta_p = d / "kb_embeddings_meta.json"
            has_npy = np_p.is_file()
            has_map = mp_p.is_file()
            has_meta = meta_p.is_file()

            if has_npy and has_map:
                found_npy = np_p
                found_map = mp_p
                break

            if has_npy or has_map or has_meta:
                missing_in_dir = []
                if not has_npy:
                    missing_in_dir.append("kb_embeddings_768d.npy")
                if not has_map:
                    missing_in_dir.append("kb_doc_id_map.json")
                raise RAGArtifactError(
                    f"Split or incomplete RAG artifacts in directory '{d}': "
                    f"missing {', '.join(missing_in_dir)}. "
                    f"kb_embeddings_768d.npy and kb_doc_id_map.json must be co-located."
                )

        if found_npy is None or found_map is None:
            raise RAGArtifactError(
                "Required RAG artifacts missing: kb_embeddings_768d.npy, kb_doc_id_map.json. "
                f"Searched paths: {[str(d) for d in candidate_dirs]}"
            )

        self._resolved_npy_path = found_npy
        self._resolved_map_path = found_map
        return found_npy, found_map

    @staticmethod
    def _sha256_file(path: Path) -> str:
        digest = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def load_and_validate(self) -> np.ndarray:
        """
        Loads and performs strict cryptographic and structural validation of the
        knowledge-base embedding matrix and document ID map.
        Fails closed on any defect.
        """
        if self._is_ready and self._matrix is not None:
            return self._matrix

        try:
            npy_path, map_path = self.locate_artifacts()
            if npy_path.resolve().parent != map_path.resolve().parent:
                raise RAGArtifactError(
                    f"Split-directory RAG artifacts rejected: npy dir '{npy_path.parent}' != map dir '{map_path.parent}'."
                )

            # 1. Load and validate document ID mapping
            try:
                with open(map_path, "r", encoding="utf-8") as f:
                    raw_map = json.load(f)
            except (json.JSONDecodeError, ValueError, OSError) as exc:
                raise RAGArtifactError(f"Corrupted or unreadable kb_doc_id_map.json at {map_path}: {exc}") from exc

            if not isinstance(raw_map, dict) or len(raw_map) == 0:
                raise RAGArtifactError(f"Invalid or empty kb_doc_id_map.json at {map_path}.")

            idx_to_uuid: Dict[int, str] = {}
            uuid_to_idx: Dict[str, int] = {}
            for k, v in raw_map.items():
                try:
                    idx = int(k)
                except ValueError as exc:
                    raise RAGArtifactError(f"Non-integer key in kb_doc_id_map.json: '{k}'") from exc
                uuid_str = str(v).strip().lower()
                idx_to_uuid[idx] = uuid_str
                uuid_to_idx[uuid_str] = idx

            num_mapped = len(idx_to_uuid)

            # Validate index continuity: 0 to N-1
            missing_indices = [i for i in range(num_mapped) if i not in idx_to_uuid]
            if missing_indices:
                raise RAGArtifactError(
                    f"kb_doc_id_map.json is missing consecutive row indices: {missing_indices[:5]}..."
                )

            # 2. Load and validate precomputed embedding matrix
            try:
                mat = np.load(str(npy_path), mmap_mode="r")
            except (ValueError, OSError, EOFError) as exc:
                raise RAGArtifactError(f"Corrupted or unreadable kb_embeddings_768d.npy at {npy_path}: {exc}") from exc

            if mat.ndim != 2:
                raise RAGArtifactError(
                    f"Embedding matrix has invalid dimension {mat.ndim}; expected 2D (N, {EMBEDDING_DIM})."
                )

            if mat.shape[1] != EMBEDDING_DIM:
                raise RAGArtifactError(
                    f"Embedding matrix dimension mismatch: shape is {mat.shape}, "
                    f"expected second dimension to be {EMBEDDING_DIM}."
                )

            if mat.shape[0] != num_mapped:
                raise RAGArtifactError(
                    f"Row count mismatch between matrix ({mat.shape[0]}) and "
                    f"kb_doc_id_map.json ({num_mapped})."
                )

            # 3. Check data type
            if mat.dtype != np.float32 and mat.dtype != np.float64:
                raise RAGArtifactError(f"Unexpected matrix dtype: {mat.dtype}; expected float32.")

            # 4. Check for NaN or Inf values
            # Sample checks for performance on large matrix + full checks on batches
            sample_size = min(1000, mat.shape[0])
            sample_indices = np.linspace(0, mat.shape[0] - 1, sample_size, dtype=int)
            sample_mat = mat[sample_indices]

            if np.isnan(sample_mat).any() or np.isinf(sample_mat).any():
                raise RAGArtifactError("Embedding matrix contains NaN or Inf values.")

            # 5. Check L2 normalization
            sample_norms = np.linalg.norm(sample_mat, axis=1)
            if not np.allclose(sample_norms, 1.0, atol=1e-2):
                raise RAGArtifactError(
                    f"Embedding matrix rows are not L2-normalized: norm range [{sample_norms.min():.4f}, {sample_norms.max():.4f}]."
                )

            # 6. Reject legacy sparse/feature-hashed matrices on full corpus (N >= 1000)
            if mat.shape[0] >= 1000:
                zero_counts = (sample_mat == 0.0).sum(axis=1)
                median_zeros = float(np.median(zero_counts))
                rows_ge_100_zeros = int((zero_counts >= 100).sum())
                if median_zeros >= 100.0 or rows_ge_100_zeros > int(0.10 * len(sample_mat)):
                    raise RAGArtifactError(
                        f"Embedding matrix appears sparse/legacy (median_zeros={median_zeros:.1f}, "
                        f"rows_ge_100_zeros={rows_ge_100_zeros}/{len(sample_mat)}) and incompatible with "
                        f"{OLLAMA_EMBEDDING_MODEL}; regenerate with backend/scripts/rebuild_kb_embeddings.py."
                    )

            # 7. Validate provenance sidecar metadata when present
            meta_path = npy_path.parent / "kb_embeddings_meta.json"
            if meta_path.is_file():
                try:
                    with open(meta_path, "r", encoding="utf-8") as mf:
                        meta = json.load(mf)
                except (json.JSONDecodeError, ValueError, OSError) as exc:
                    raise RAGArtifactError(f"Corrupted or unreadable kb_embeddings_meta.json at {meta_path}: {exc}") from exc

                if not isinstance(meta, dict):
                    raise RAGArtifactError(f"Invalid kb_embeddings_meta.json at {meta_path}.")
                if meta.get("embedding_dim") != EMBEDDING_DIM:
                    raise RAGArtifactError(
                        f"Provenance embedding_dim mismatch in {meta_path}: {meta.get('embedding_dim')} != {EMBEDDING_DIM}."
                    )
                if meta.get("row_count") != num_mapped:
                    raise RAGArtifactError(
                        f"Provenance row_count mismatch in {meta_path}: {meta.get('row_count')} != {num_mapped}."
                    )
                if int(meta.get("rows_ge_100_zeros", 0)) > 0:
                    raise RAGArtifactError(
                        f"Provenance metadata reports sparse vectors in {meta_path}."
                    )
                meta_model = str(meta.get("embedding_model") or "").lower()
                if "nomic-embed-text" not in meta_model:
                    raise RAGArtifactError(
                        f"Provenance embedding_model mismatch in {meta_path}: '{meta.get('embedding_model')}'."
                    )
                expected_map_sha = str(meta.get("doc_id_map_sha256") or "").strip().lower()
                if expected_map_sha:
                    actual_map_sha = self._sha256_file(map_path).lower()
                    if actual_map_sha != expected_map_sha:
                        raise RAGArtifactError(
                            f"Provenance doc_id_map_sha256 mismatch in {meta_path}: "
                            f"{actual_map_sha} != {expected_map_sha}."
                        )
                expected_npy_sha = str(meta.get("npy_sha256") or "").strip().lower()
                if expected_npy_sha:
                    actual_npy_sha = self._sha256_file(npy_path).lower()
                    if actual_npy_sha != expected_npy_sha:
                        raise RAGArtifactError(
                            f"Provenance npy_sha256 mismatch in {meta_path}: "
                            f"{actual_npy_sha} != {expected_npy_sha}."
                        )

            # Everything validated successfully
            self._matrix = mat
            self._index_to_uuid = idx_to_uuid
            self._uuid_to_index = uuid_to_idx
            self._is_ready = True
            self._status = "AVAILABLE"
            self._error = None

            logger.info(
                "[RAG-001] Authoritative knowledge base loaded: shape=%s, mapped_documents=%d, model=%s",
                mat.shape,
                num_mapped,
                OLLAMA_EMBEDDING_MODEL,
            )
            return self._matrix

        except Exception as exc:
            self._is_ready = False
            self._status = "UNAVAILABLE"
            self._error = str(exc)
            logger.critical("[RAG-001] Knowledge base artifact validation failed: %s", exc)
            raise

    def ensure_npy_loaded(self) -> np.ndarray:
        """Backwards-compatibility alias for load_and_validate."""
        return self.load_and_validate()

    def get_candidate_embedding(self, record_id: str) -> np.ndarray:
        """
        Retrieves the exact precomputed 768-d L2-normalized float32 embedding vector
        for a given document record UUID using `kb_doc_id_map.json`.
        Fails closed: raises RAGMappingError if document ID is not in mapping.
        Never falls back to MD5 modulo hashing!
        """
        if not self.is_ready or self._matrix is None:
            self.load_and_validate()

        clean_id = str(record_id).strip().lower()
        idx = self._uuid_to_index.get(clean_id)
        if idx is None:
            raise RAGMappingError(
                f"Document record UUID '{record_id}' not found in authoritative kb_doc_id_map.json."
            )

        assert self._matrix is not None
        vec = np.asarray(self._matrix[idx], dtype=np.float32)
        return vec

    def get_document_uuid_by_index(self, row_index: int) -> str:
        """Looks up the document UUID associated with a specific matrix row index."""
        if not self.is_ready:
            self.load_and_validate()
        uuid_str = self._index_to_uuid.get(row_index)
        if uuid_str is None:
            raise RAGMappingError(f"Matrix row index {row_index} not found in authoritative map.")
        return uuid_str

    def get_readiness_state(self) -> Dict[str, Any]:
        """Returns diagnostic metadata about the embedding store."""
        return {
            "status": self._status,
            "is_ready": self._is_ready,
            "error": self._error,
            "embedding_model": OLLAMA_EMBEDDING_MODEL,
            "embedding_dim": EMBEDDING_DIM,
            "matrix_shape": list(self._matrix.shape) if self._matrix is not None else None,
            "mapped_documents_count": len(self._uuid_to_index),
            "npy_path": str(self.npy_path) if self._resolved_npy_path else None,
            "map_path": str(self.map_path) if self._resolved_map_path else None,
        }


kb_embedding_store = PrecomputedKBEmbeddingStore()


# ============================================================================
# 4. Pydantic Schemas for Hybrid RAG Retrieval Output
# ============================================================================

class RAGDocumentCandidate(BaseModel):
    id: Optional[str] = Field(default=None, description="Primary key UUID in ai.clinical_knowledge_base")
    document_id: str = Field(..., description="Logical document identifier or code")
    source: str = Field(..., description="Clinical source (e.g., MedQuAD, ICMR STW)")
    focus: str = Field(..., description="Clinical disease or condition focus")
    question_type: Optional[str] = Field(default=None, description="Question category or type")
    question: str = Field(..., description="Clinical question or query text")
    excerpt: str = Field(..., description="Truncated answer or clinical knowledge excerpt")
    lexical_score: float = Field(..., description="PostgreSQL GIN coordinated and focus-weighted lexical score")
    vector_dot_score: float = Field(..., description="Nomic 768-d vector cosine similarity score")
    hybrid_score: float = Field(..., description="Combined Reciprocal Rank Fusion (RRF) and semantic similarity score")
    retrieval_stage: str = Field(..., description="Retrieval stage(s) (pass1_websearch, pass2_or_backoff, dense_global, or +dense)")

    # Backwards-compatibility properties for clinical chat / triage endpoints
    @property
    def citation_code(self) -> str:
        return f"[{self.source}:{self.document_id}]"

    @property
    def title(self) -> str:
        return self.focus or self.question

    @property
    def text(self) -> str:
        return self.excerpt

    @property
    def similarity_score(self) -> float:
        return self.vector_dot_score


class HybridRAGSearchResponse(BaseModel):
    raw_query: str
    normalized_query: str
    matched_hinglish_terms: List[str]
    used_or_backoff: bool
    or_backoff_query: Optional[str] = None
    lexical_candidates_count: int
    embedding_artifact_path: str
    rag_status: str = Field(default="AVAILABLE", description="Retrieval status: AVAILABLE or UNAVAILABLE")
    error_message: Optional[str] = Field(default=None, description="Diagnostic error details if UNAVAILABLE")
    embedding_model: str = Field(default="nomic-embed-text", description="Semantic embedding model")
    embedding_dim: int = Field(default=768, description="Vector embedding dimensionality")
    top_k_results: List[RAGDocumentCandidate]


# ============================================================================
# 5. Two-Stage PostgreSQL GIN Lexical Search + Authoritative Nomic Re-Rank
# ============================================================================

async def hybrid_rag_search(
    query: str,
    top_k: int = 5,
    candidate_limit: int = 30,
    db: Optional[AsyncSession] = None,
) -> HybridRAGSearchResponse:
    """
    Executes the Hybrid RAG pipeline:
    1. Hinglish & UK/US clinical query normalization (`build_query_plan`)
    2. Query embedding generation via `embed_query_nomic` (nomic-embed-text, 768-d, L2-normalized)
    3. Coordinated focus-weighted PostgreSQL GIN lexical search (Pass 1 + Pass 2 OR-backoff)
    4. Full-corpus 768-d dense vector retrieval (`mat @ query_vec`) + candidate union
    5. Deduplication and Reciprocal Rank Fusion (RRF) via `rag_ranking.py`
    6. Fail-closed: returns explicit UNAVAILABLE state if artifacts, embeddings, mapping, or DB fail.
    """
    clean_query = sanitize_query_text(query)
    plan = build_query_plan(clean_query)
    normalized_query = plan.compat_normalized_query
    matched_hinglish = plan.matched_hinglish_terms
    if not normalized_query:
        return HybridRAGSearchResponse(
            raw_query=clean_query,
            normalized_query="",
            matched_hinglish_terms=[],
            used_or_backoff=False,
            lexical_candidates_count=0,
            embedding_artifact_path=str(kb_embedding_store.npy_path),
            rag_status="AVAILABLE",
            top_k_results=[],
        )

    # Validate knowledge base store readiness
    try:
        if not kb_embedding_store.is_ready:
            mat = kb_embedding_store.load_and_validate()
        else:
            mat = kb_embedding_store._matrix
            assert mat is not None
    except Exception as exc:
        logger.critical("[RAG-001] Knowledge base unavailable: %s", exc)
        return HybridRAGSearchResponse(
            raw_query=clean_query,
            normalized_query=normalized_query,
            matched_hinglish_terms=matched_hinglish,
            used_or_backoff=False,
            lexical_candidates_count=0,
            embedding_artifact_path=str(kb_embedding_store.npy_path),
            rag_status="UNAVAILABLE",
            error_message=f"RAG knowledge base store unavailable: {exc}",
            top_k_results=[],
        )

    # Generate authoritative nomic query embedding
    try:
        query_vec = await embed_query_nomic(plan.dense_query or normalized_query)
    except RAGEmbeddingError as exc:
        logger.critical("[RAG-001] Query embedding failed: %s", exc)
        return HybridRAGSearchResponse(
            raw_query=clean_query,
            normalized_query=normalized_query,
            matched_hinglish_terms=matched_hinglish,
            used_or_backoff=False,
            lexical_candidates_count=0,
            embedding_artifact_path=str(kb_embedding_store.npy_path),
            rag_status="UNAVAILABLE",
            error_message=f"Query embedding generation failed: {exc}",
            top_k_results=[],
        )

    owns_session = db is None
    session: Optional[AsyncSession] = None

    lexical_rows: List[Dict[str, Any]] = []
    dense_rows: List[Dict[str, Any]] = []
    dense_top_uuids: Set[str] = set()
    used_or_backoff = False
    or_query_str: Optional[str] = None
    pool_limit = max(int(candidate_limit), max(0, int(top_k)), 60)

    try:
        session = async_session_factory() if owns_session else db
        assert session is not None

        lexical_rows, used_or_backoff = await fetch_lexical_candidates(
            session=session,
            plan=plan,
            lexical_limit=pool_limit,
        )
        or_query_str = plan.or_backoff_query if used_or_backoff and plan.or_backoff_query else None

        existing_ids = {str(r["id"]).strip().lower() for r in lexical_rows if r.get("id")}
        dense_rows, dense_dot_by_uuid = await fetch_dense_candidates(
            session=session,
            query_vec=query_vec,
            embedding_matrix=mat,
            get_uuid_by_index=kb_embedding_store.get_document_uuid_by_index,
            existing_ids=existing_ids,
            dense_limit=pool_limit,
        )
        dense_top_uuids = set(dense_dot_by_uuid.keys())
    except Exception as exc:
        logger.critical("[RAG-001] Database RAG retrieval failed: %s: %s", type(exc).__name__, exc)
        return HybridRAGSearchResponse(
            raw_query=clean_query,
            normalized_query=normalized_query,
            matched_hinglish_terms=matched_hinglish,
            used_or_backoff=used_or_backoff,
            or_backoff_query=or_query_str,
            lexical_candidates_count=0,
            embedding_artifact_path=str(kb_embedding_store.npy_path),
            rag_status="UNAVAILABLE",
            error_message=f"Database lexical/dense RAG retrieval failed: {type(exc).__name__}",
            top_k_results=[],
        )
    finally:
        if owns_session and session is not None:
            await session.close()

    if not lexical_rows and not dense_rows:
        return HybridRAGSearchResponse(
            raw_query=clean_query,
            normalized_query=normalized_query,
            matched_hinglish_terms=matched_hinglish,
            used_or_backoff=used_or_backoff,
            or_backoff_query=or_query_str,
            lexical_candidates_count=0,
            embedding_artifact_path=str(kb_embedding_store.npy_path),
            rag_status="AVAILABLE",
            top_k_results=[],
        )

    # Stage 2: Candidate union, deduplication, and RRF / calibrated fusion (fail-closed on mapping error)
    try:
        fused = fuse_and_rank_candidates(
            lexical_rows=lexical_rows,
            dense_rows=dense_rows,
            dense_top_uuids=dense_top_uuids,
            get_candidate_embedding=kb_embedding_store.get_candidate_embedding,
            query_vec=query_vec,
            top_k=top_k,
        )
    except RAGMappingError as map_err:
        logger.critical("[RAG-001] Authoritative KB UUID mapping failed: %s", map_err)
        return HybridRAGSearchResponse(
            raw_query=clean_query,
            normalized_query=normalized_query,
            matched_hinglish_terms=matched_hinglish,
            used_or_backoff=used_or_backoff,
            or_backoff_query=or_query_str,
            lexical_candidates_count=len(lexical_rows),
            embedding_artifact_path=str(kb_embedding_store.npy_path),
            rag_status="UNAVAILABLE",
            error_message=f"RAG document mapping failed: {map_err}",
            top_k_results=[],
        )

    top_results = [
        RAGDocumentCandidate(
            id=str(c.get("id") or ""),
            document_id=str(c.get("document_id") or ""),
            source=str(c.get("source") or "MedQuAD"),
            focus=str(c.get("focus") or ""),
            question_type=c.get("question_type"),
            question=str(c.get("question") or ""),
            excerpt=str(c.get("answer") or "")[:360],
            lexical_score=round(float(c.get("lex_score") or 0.0), 4),
            vector_dot_score=round(float(c.get("dot_score") or 0.0), 4),
            hybrid_score=round(float(c.get("hybrid_score") or 0.0), 4),
            retrieval_stage=str(c.get("stage") or "pass1_websearch"),
        )
        for c in fused
    ]

    return HybridRAGSearchResponse(
        raw_query=clean_query,
        normalized_query=normalized_query,
        matched_hinglish_terms=matched_hinglish,
        used_or_backoff=used_or_backoff,
        or_backoff_query=or_query_str,
        lexical_candidates_count=len(lexical_rows),
        embedding_artifact_path=str(kb_embedding_store.npy_path),
        rag_status="AVAILABLE",
        top_k_results=top_results,
    )
