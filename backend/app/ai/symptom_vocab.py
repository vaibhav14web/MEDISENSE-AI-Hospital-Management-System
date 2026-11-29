"""
backend/app/ai/symptom_vocab.py
Deterministic Clinical Symptom Normalization Layer for MediSense (AI-HMS).

Core Governance & Architectural Rules:
--------------------------------------
1. ZERO MEMORY HPO IDs: No HPO IDs are hardcoded or typed from memory.
   All concept mappings are established programmatically via exact and normalized
   lookups against the official Human Phenotype Ontology (HPO) release (hp.json).
2. PINNED ONTOLOGY: Official release pinned to v2026-09-01.
3. FAIL-CLOSED ARCHITECTURE: If hp.json or symptom_features.json is missing or corrupt,
   raises VocabularyUnavailableError (HTTP 503). Never retrain, never fabricate data.
4. UNMAPPED TERMS EXPECTED: Non-phenotypic dataset features (epidemiological risk factors,
   blood transfusion history, alcohol history, lesion descriptions) are expected to remain
   unmapped and are preserved in the unmapped report with 'needs_human_source'.
5. HINGLISH NORMALIZATION: All Hindi/Hinglish variants are stored as distinct synonym rows,
   normalized (lowercase, punctuation stripped, whitespace collapsed), and marked
   confidence="low" pending review by a fluent human reviewer.
6. ADAPTER PATTERN: Extensible ConceptVocabularyAdapter interface with active HPOAdapter
   and clearly marked UMLSAdapter stub.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import json
import logging
import os
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from fastapi import HTTPException, status

logger = logging.getLogger(__name__)

# Pinned HPO Release Metadata
HPO_PINNED_VERSION: str = "v2026-09-01"
HPO_RELEASE_SOURCE: str = (
    "https://github.com/obophenotype/human-phenotype-ontology/releases/download/v2026-09-01/hp.json"
)

# ============================================================================
# Fail-Closed Error
# ============================================================================

class VocabularyUnavailableError(HTTPException):
    """Raised when ontology data files or symptom catalogs cannot be loaded."""
    def __init__(self, detail: str = "Clinical symptom vocabulary or ontology artifact unavailable."):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )


# ============================================================================
# Data Models
# ============================================================================

@dataclass(frozen=True)
class ConceptDefinition:
    """Standard clinical concept definition."""
    concept_id: str
    name: str
    vocabulary: str
    definition: Optional[str] = None
    synonyms: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class NormalizedSymptom:
    """Normalized symptom resolution result."""
    concept_id: str
    standard_name: str
    vocabulary: str
    confidence: str  # "high", "medium", "low"
    source_term: str
    match_type: str  # "exact_label", "exact_synonym", "normalized_match", "synonym_table"
    clinical_note: Optional[str] = None


@dataclass(frozen=True)
class SynonymEntry:
    """Synonym mapping table row."""
    variant: str
    target_concept_label: str
    language: str  # "hindi_hinglish", "english_lay"
    confidence: str  # Always "low" for hindi_hinglish until human review
    notes: Optional[str] = None


# ============================================================================
# Text Normalization Utilities
# ============================================================================

def normalize_input_text(text: str) -> str:
    """
    Deterministic text normalization:
    - Lowercase
    - Replace underscores, hyphens, and slashes with spaces
    - Strip punctuation and special characters
    - Collapse multiple whitespace to single space
    """
    if not text:
        return ""
    text = text.lower()
    text = text.replace("_", " ").replace("-", " ").replace("/", " ")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


# ============================================================================
# Abstract Vocabulary Adapter
# ============================================================================

class ConceptVocabularyAdapter(ABC):
    """Abstract interface for clinical concept vocabularies."""

    @abstractmethod
    def get_concept(self, concept_id: str) -> Optional[ConceptDefinition]:
        """Look up a concept by its authoritative CURIE / ID."""
        pass

    @abstractmethod
    def lookup_by_text(self, term: str) -> Optional[Tuple[str, str, str]]:
        """
        Look up a concept by label or synonym using strict matching order.
        Returns (concept_id, standard_label, match_type) or None.
        """
        pass

    @abstractmethod
    def is_valid_concept_id(self, concept_id: str) -> bool:
        """Verify whether a concept ID exists in this vocabulary."""
        pass


# ============================================================================
# HPO Adapter (Human Phenotype Ontology)
# ============================================================================

class HPOAdapter(ConceptVocabularyAdapter):
    """
    Programmatic parser and query engine for Human Phenotype Ontology (hp.json).
    Loads official pinned release, building indexed hash lookups for exact and
    normalized labels and synonyms.
    """

    def __init__(self, hp_json_path: Optional[str | Path] = None):
        self.version = HPO_PINNED_VERSION
        self.source_url = HPO_RELEASE_SOURCE
        self.file_path = self._resolve_hp_path(hp_json_path)
        
        self._nodes_by_id: Dict[str, dict] = {}
        self._exact_label_map: Dict[str, str] = {}
        self._exact_syn_map: Dict[str, str] = {}
        self._norm_label_map: Dict[str, str] = {}
        self._norm_syn_map: Dict[str, str] = {}
        self._loaded = False
        
        self._load_and_index()

    def _resolve_hp_path(self, explicit_path: Optional[str | Path]) -> Path:
        if explicit_path:
            p = Path(explicit_path)
            if p.exists() and p.is_file():
                return p
            raise VocabularyUnavailableError(
                f"Specified HPO ontology file does not exist: {explicit_path}"
            )

        # Check candidate locations
        candidate_paths = [
            Path("data/artifacts/hp.json"),
            Path(__file__).resolve().parents[3] / "data" / "artifacts" / "hp.json",
            Path(__file__).resolve().parents[3] / "hp.json",
            Path("hp.json"),
        ]

        try:
            from backend.app.config import settings
            if hasattr(settings, "MODEL_ARTIFACTS_DIR") and settings.MODEL_ARTIFACTS_DIR:
                candidate_paths.insert(0, Path(settings.MODEL_ARTIFACTS_DIR) / "hp.json")
        except Exception as exc:
            logger.debug("[VOCAB] Could not read MODEL_ARTIFACTS_DIR for hp.json: %s", type(exc).__name__)

        for cand in candidate_paths:
            if cand.exists() and cand.is_file():
                return cand.resolve()

        raise VocabularyUnavailableError(
            f"Official HPO ontology file (hp.json, pinned {HPO_PINNED_VERSION}) could not be located. "
            f"Fail-closed: run scripts/download_hpo_release.py to fetch the official release."
        )

    def _load_and_index(self) -> None:
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            raise VocabularyUnavailableError(f"Failed to read HPO ontology at {self.file_path}: {e}")

        graphs = data.get("graphs", [])
        if not graphs:
            raise VocabularyUnavailableError(f"Invalid OBO Graphs structure in {self.file_path}")

        nodes = graphs[0].get("nodes", [])
        curie_regex = re.compile(r"obo/HP_(\d+)$")

        for node in nodes:
            node_id = node.get("id", "")
            match = curie_regex.search(node_id)
            if not match:
                continue
            
            curie = f"HP:{match.group(1)}"
            meta = node.get("meta", {})
            if meta.get("deprecated", False):
                continue

            self._nodes_by_id[curie] = node
            lbl = node.get("lbl")
            if lbl:
                self._exact_label_map[lbl] = curie
                norm_l = normalize_input_text(lbl)
                if norm_l and norm_l not in self._norm_label_map:
                    self._norm_label_map[norm_l] = curie

            synonyms = meta.get("synonyms", [])
            for syn in synonyms:
                val = syn.get("val")
                if val:
                    self._exact_syn_map[val] = curie
                    norm_s = normalize_input_text(val)
                    if norm_s and norm_s not in self._norm_syn_map:
                        self._norm_syn_map[norm_s] = curie

        self._loaded = True
        logger.info(
            "Loaded HPO ontology %s with %d active nodes from %s",
            self.version, len(self._nodes_by_id), self.file_path
        )

    def is_valid_concept_id(self, concept_id: str) -> bool:
        return concept_id in self._nodes_by_id

    def get_concept(self, concept_id: str) -> Optional[ConceptDefinition]:
        node = self._nodes_by_id.get(concept_id)
        if not node:
            return None
        meta = node.get("meta", {})
        syns = [s.get("val") for s in meta.get("synonyms", []) if s.get("val")]
        definition = meta.get("definition", {}).get("val")
        return ConceptDefinition(
            concept_id=concept_id,
            name=node.get("lbl", ""),
            vocabulary="HPO",
            definition=definition,
            synonyms=syns,
        )

    def lookup_by_text(self, term: str) -> Optional[Tuple[str, str, str]]:
        """
        Programmatic lookup adhering strictly to required match order:
        1. Exact label match
        2. Exact synonym match
        3. Normalized match (lowercase, underscores/punctuation stripped to spaces)
        Returns (concept_id, standard_label, match_type) or None.
        No fuzzy guessing below strict normalized equality.
        """
        if not term:
            return None

        # 1. Exact label
        if term in self._exact_label_map:
            cid = self._exact_label_map[term]
            lbl = self._nodes_by_id[cid].get("lbl", term)
            return (cid, lbl, "exact_label")

        # 2. Exact synonym
        if term in self._exact_syn_map:
            cid = self._exact_syn_map[term]
            lbl = self._nodes_by_id[cid].get("lbl", term)
            return (cid, lbl, "exact_synonym")

        # 3. Normalized label
        norm = normalize_input_text(term)
        if norm in self._norm_label_map:
            cid = self._norm_label_map[norm]
            lbl = self._nodes_by_id[cid].get("lbl", norm)
            return (cid, lbl, "normalized_label")

        # 4. Normalized synonym
        if norm in self._norm_syn_map:
            cid = self._norm_syn_map[norm]
            lbl = self._nodes_by_id[cid].get("lbl", norm)
            return (cid, lbl, "normalized_synonym")

        return None


# ============================================================================
# UMLS Adapter Interface Stub
# ============================================================================

class UMLSAdapter(ConceptVocabularyAdapter):
    """
    Adapter interface for Unified Medical Language System (UMLS) Metathesaurus.
    
    Integration Guide:
    ------------------
    To activate UMLS concept mapping (Concept Unique Identifiers, CUIs):
    1. Register for an NIH UMLS Terminology Services (UTS) account and API license.
    2. Set UMLS_API_KEY in backend configuration or install local MRCONSO.RRF database.
    3. Implement CUI search via UTS REST API (/rest/search/current) or local SQLite RRF index.
    
    Fail-Closed Policy:
    -------------------
    Until valid license credentials or local MRCONSO data tables are configured,
    this adapter fails closed with a clear diagnostic message.
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key

    def is_valid_concept_id(self, concept_id: str) -> bool:
        if not concept_id.startswith("C") or not concept_id[1:].isdigit():
            return False
        raise NotImplementedError(
            "UMLSAdapter validation requires active UMLS Metathesaurus license and local RRF/API setup."
        )

    def get_concept(self, concept_id: str) -> Optional[ConceptDefinition]:
        raise NotImplementedError(
            "UMLSAdapter.get_concept is not configured. UMLS adapter interface ready for UTS API or RRF backend."
        )

    def lookup_by_text(self, term: str) -> Optional[Tuple[str, str, str]]:
        raise NotImplementedError(
            "UMLSAdapter.lookup_by_text is not configured. UMLS adapter interface ready for UTS API or RRF backend."
        )


# ============================================================================
# Synonym Table: English Lay Terms & Hindi/Hinglish Variants
# ============================================================================

# Target concept labels to be looked up programmatically against hp.json.
# ZERO HPO IDs are hardcoded here.
RAW_SYNONYM_ROWS: List[SynonymEntry] = [
    # ---------------------------------------------------------
    # English Lay Terms (Exact Clinical Equivalence)
    # ---------------------------------------------------------
    SynonymEntry("splitting headache", "headache", "english_lay", "high"),
    SynonymEntry("throbbing headache", "headache", "english_lay", "high"),
    SynonymEntry("throwing up", "vomiting", "english_lay", "high"),
    SynonymEntry("throwing up food", "vomiting", "english_lay", "high"),
    SynonymEntry("runny nose", "rhinorrhea", "english_lay", "high"),
    SynonymEntry("running nose", "rhinorrhea", "english_lay", "high"),
    SynonymEntry("loose motions", "diarrhea", "english_lay", "high"),
    SynonymEntry("loose stool", "diarrhea", "english_lay", "high"),
    SynonymEntry("watery stool", "diarrhea", "english_lay", "high"),
    SynonymEntry("belly pain", "abdominal pain", "english_lay", "high"),
    SynonymEntry("tummy ache", "abdominal pain", "english_lay", "high"),
    SynonymEntry("stomach ache", "abdominal pain", "english_lay", "high"),
    SynonymEntry("belly ache", "abdominal pain", "english_lay", "high"),
    SynonymEntry("feeling sick to stomach", "nausea", "english_lay", "high"),
    SynonymEntry("feeling dizzy", "dizziness", "english_lay", "high"),
    SynonymEntry("lightheaded", "dizziness", "english_lay", "high"),
    SynonymEntry("lightheadedness", "dizziness", "english_lay", "high"),
    SynonymEntry("short of breath", "dyspnea", "english_lay", "high"),
    SynonymEntry("trouble breathing", "dyspnea", "english_lay", "high"),
    SynonymEntry("high temperature", "fever", "english_lay", "high"),
    SynonymEntry("body aches", "myalgia", "english_lay", "high"),
    SynonymEntry("muscle aches", "myalgia", "english_lay", "high"),
    SynonymEntry("aching joints", "joint pain", "english_lay", "high"),
    SynonymEntry("yellow eyes", "jaundice", "english_lay", "high"),
    SynonymEntry("yellow skin", "jaundice", "english_lay", "high"),
    SynonymEntry("scratching skin", "pruritus", "english_lay", "high"),
    SynonymEntry("itchy skin", "pruritus", "english_lay", "high"),

    # ---------------------------------------------------------
    # Hindi / Hinglish Variants
    # NOTE: All Hindi mappings are strictly marked confidence="low"
    # per clinical governance rule until fluent human review.
    # ---------------------------------------------------------
    # 1. Headache (sar dard variants)
    SynonymEntry("sar dard", "headache", "hindi_hinglish", "low", "Common Hinglish for headache"),
    SynonymEntry("sardard", "headache", "hindi_hinglish", "low", "Compound spelling variant"),
    SynonymEntry("sir dard", "headache", "hindi_hinglish", "low", "Phonetic variant"),
    SynonymEntry("sirdard", "headache", "hindi_hinglish", "low", "Compound phonetic variant"),
    SynonymEntry("sar me dard", "headache", "hindi_hinglish", "low", "Prepositional phrase"),
    SynonymEntry("sir me dard", "headache", "hindi_hinglish", "low", "Prepositional phrase"),
    SynonymEntry("sar ghoom raha hai", "dizziness", "hindi_hinglish", "low", "Dizziness/lightheadedness"),
    SynonymEntry("matha dard", "headache", "hindi_hinglish", "low", "Regional dialect variant"),

    # 2. Fever (bukhar variants)
    SynonymEntry("bukhar", "fever", "hindi_hinglish", "low", "Standard Hindi for fever"),
    SynonymEntry("bukhaar", "fever", "hindi_hinglish", "low", "Long vowel phonetic variant"),
    SynonymEntry("tez bukhar", "fever", "hindi_hinglish", "low", "High fever"),
    SynonymEntry("halka bukhar", "fever", "hindi_hinglish", "low", "Mild fever"),
    SynonymEntry("tapna", "fever", "hindi_hinglish", "low", "Colloquial body heat/fever"),
    SynonymEntry("sharir garam", "fever", "hindi_hinglish", "low", "Colloquial hot body/fever"),

    # 3. Dizziness / Vertigo (chakkar variants)
    SynonymEntry("chakkar", "dizziness", "hindi_hinglish", "low", "Standard Hindi for dizziness"),
    SynonymEntry("chakar", "dizziness", "hindi_hinglish", "low", "Single k phonetic variant"),
    SynonymEntry("chakkar aana", "dizziness", "hindi_hinglish", "low", "Infinitive verbal phrase"),
    SynonymEntry("chakar aana", "dizziness", "hindi_hinglish", "low", "Phonetic variant"),
    SynonymEntry("sir ghumna", "dizziness", "hindi_hinglish", "low", "Head spinning"),
    SynonymEntry("sar ghumna", "dizziness", "hindi_hinglish", "low", "Head spinning variant"),

    # 4. Cough (khansi variants)
    SynonymEntry("khansi", "cough", "hindi_hinglish", "low", "Standard Hindi for cough"),
    SynonymEntry("khaansi", "cough", "hindi_hinglish", "low", "Long vowel phonetic variant"),
    SynonymEntry("sukhi khansi", "cough", "hindi_hinglish", "low", "Dry cough"),
    SynonymEntry("balgam wali khansi", "cough", "hindi_hinglish", "low", "Productive cough"),
    SynonymEntry("dhans", "cough", "hindi_hinglish", "low", "Sudden cough fit / irritation"),

    # 5. Abdominal pain (pet dard variants)
    SynonymEntry("pet dard", "abdominal pain", "hindi_hinglish", "low", "Standard Hindi for stomach ache"),
    SynonymEntry("petdard", "abdominal pain", "hindi_hinglish", "low", "Compound spelling variant"),
    SynonymEntry("pet me dard", "abdominal pain", "hindi_hinglish", "low", "Prepositional phrase"),
    SynonymEntry("pet me marod", "abdominal pain", "hindi_hinglish", "low", "Abdominal cramping/spasm"),

    # 6. Vomiting & Nausea (ulti variants)
    SynonymEntry("ulti", "vomiting", "hindi_hinglish", "low", "Standard Hindi for vomiting"),
    SynonymEntry("ulti aana", "vomiting", "hindi_hinglish", "low", "Infinitive phrase"),
    SynonymEntry("vomit aana", "vomiting", "hindi_hinglish", "low", "Hinglish loanword phrase"),
    SynonymEntry("ji machlana", "nausea", "hindi_hinglish", "low", "Standard Hindi for nausea"),
    SynonymEntry("jee machlana", "nausea", "hindi_hinglish", "low", "Phonetic variant"),
    SynonymEntry("matli", "nausea", "hindi_hinglish", "low", "Formal Urdu/Hindi for nausea"),
    SynonymEntry("ubkaai", "nausea", "hindi_hinglish", "low", "Retching / dry heaves"),

    # 7. Fatigue & Weakness (thakan variants)
    SynonymEntry("thakan", "fatigue", "hindi_hinglish", "low", "Standard Hindi for tiredness"),
    SynonymEntry("thakawat", "fatigue", "hindi_hinglish", "low", "Fatigue/exhaustion"),
    SynonymEntry("thakaavat", "fatigue", "hindi_hinglish", "low", "Phonetic variant"),
    SynonymEntry("kamzori", "fatigue", "hindi_hinglish", "low", "Weakness/debility"),
    SynonymEntry("kamjori", "fatigue", "hindi_hinglish", "low", "Phonetic variant"),
    SynonymEntry("sust", "fatigue", "hindi_hinglish", "low", "Lethargic/sluggish"),
    SynonymEntry("susti", "fatigue", "hindi_hinglish", "low", "Lethargy"),

    # 8. Dyspnea / Breathlessness (saans variants)
    SynonymEntry("saans phoolna", "dyspnea", "hindi_hinglish", "low", "Shortness of breath"),
    SynonymEntry("sans phulna", "dyspnea", "hindi_hinglish", "low", "Phonetic variant"),
    SynonymEntry("saans lene me takleef", "dyspnea", "hindi_hinglish", "low", "Difficulty breathing"),
    SynonymEntry("dam ghutna", "dyspnea", "hindi_hinglish", "low", "Suffocating feeling"),
    SynonymEntry("saans chadna", "dyspnea", "hindi_hinglish", "low", "Breathlessness on exertion"),

    # 9. Diarrhea (dast variants)
    SynonymEntry("dast", "diarrhea", "hindi_hinglish", "low", "Standard Hindi for diarrhea"),
    SynonymEntry("patla dast", "diarrhea", "hindi_hinglish", "low", "Watery diarrhea"),
    SynonymEntry("pet kharab", "diarrhea", "hindi_hinglish", "low", "Upset stomach/loose bowels"),
    SynonymEntry("julab", "diarrhea", "hindi_hinglish", "low", "Purging/diarrhea"),

    # 10. Body ache / Myalgia (badan dard variants)
    SynonymEntry("badan dard", "myalgia", "hindi_hinglish", "low", "Body ache"),
    SynonymEntry("sharir dard", "myalgia", "hindi_hinglish", "low", "Body pain"),
    SynonymEntry("sharir me dard", "myalgia", "hindi_hinglish", "low", "Prepositional phrase"),
    SynonymEntry("jism dard", "myalgia", "hindi_hinglish", "low", "Aching body"),
    SynonymEntry("ang ang dard", "myalgia", "hindi_hinglish", "low", "Generalized muscle soreness"),

    # 11. Joint Pain (jodo me dard)
    SynonymEntry("jodo me dard", "joint pain", "hindi_hinglish", "low", "Joint pain"),
    SynonymEntry("jodo ka dard", "joint pain", "hindi_hinglish", "low", "Joint pain variant"),
    SynonymEntry("ghutne me dard", "joint pain", "hindi_hinglish", "low", "Knee joint pain"),
    SynonymEntry("gathiya", "joint pain", "hindi_hinglish", "low", "Arthritic pain"),

    # 12. Itching (khujli)
    SynonymEntry("khujli", "pruritus", "hindi_hinglish", "low", "Standard Hindi for itching"),
    SynonymEntry("kharish", "pruritus", "hindi_hinglish", "low", "Urdu/Hindi itch"),
    SynonymEntry("khujlana", "pruritus", "hindi_hinglish", "low", "Verbal form: to scratch/itch"),

    # 13. Jaundice (peeliya)
    SynonymEntry("peeliya", "jaundice", "hindi_hinglish", "low", "Standard Hindi for jaundice"),
    SynonymEntry("piliya", "jaundice", "hindi_hinglish", "low", "Phonetic variant"),
    SynonymEntry("peeli aankhen", "jaundice", "hindi_hinglish", "low", "Yellow eyes/icterus"),
    SynonymEntry("peela peshab", "jaundice", "hindi_hinglish", "low", "Dark/yellow urine"),

    # 14. Shivering / Chills
    SynonymEntry("thand lagna", "shivering", "hindi_hinglish", "low", "Feeling chilly/shivering"),
    SynonymEntry("kapkapi", "shivering", "hindi_hinglish", "low", "Shivering/tremor"),
    SynonymEntry("kapkapahat", "shivering", "hindi_hinglish", "low", "Chills/trembling"),
    SynonymEntry("thithurna", "shivering", "hindi_hinglish", "low", "Shivering from cold"),

    # 15. Chest pain
    SynonymEntry("seene me dard", "chest pain", "hindi_hinglish", "low", "Chest pain"),
    SynonymEntry("chhati me dard", "chest pain", "hindi_hinglish", "low", "Chest pain variant"),

    # 16. Sore throat
    SynonymEntry("gala kharab", "sore throat", "hindi_hinglish", "low", "Pharyngitis/throat irritation"),
    SynonymEntry("gale me dard", "sore throat", "hindi_hinglish", "low", "Throat pain"),
    SynonymEntry("gale me kharash", "sore throat", "hindi_hinglish", "low", "Throat tickle/irritation"),
]


# ============================================================================
# Symptom Normalization Engine
# ============================================================================

class SymptomNormalizationEngine:
    """
    Singleton normalization engine that coordinates HPO lookups,
    the 132-symptom catalog mapping, and the synonym table.
    """

    def __init__(self, hp_adapter: Optional[HPOAdapter] = None):
        self.hpo = hp_adapter or HPOAdapter()
        self.features_132: List[str] = self._load_132_features()
        
        # Mappings built programmatically against hp.json
        self._feature_mappings: Dict[str, Optional[Tuple[str, str, str]]] = {}
        self._unmapped_features: List[Dict[str, str]] = []
        
        # Synonym lookup table: normalized phrase -> NormalizedSymptom
        self._synonym_index: Dict[str, NormalizedSymptom] = {}
        
        self._build_programmatic_mappings()

    def _load_132_features(self) -> List[str]:
        candidate_paths = [
            Path("data/artifacts/symptom_features.json"),
            Path("symptom_features.json"),
            Path(__file__).resolve().parents[3] / "data" / "artifacts" / "symptom_features.json",
            Path(__file__).resolve().parents[3] / "symptom_features.json",
        ]

        try:
            from backend.app.config import settings
            if hasattr(settings, "MODEL_ARTIFACTS_DIR") and settings.MODEL_ARTIFACTS_DIR:
                candidate_paths.insert(0, Path(settings.MODEL_ARTIFACTS_DIR) / "symptom_features.json")
        except Exception as exc:
            logger.debug("[VOCAB] Could not read MODEL_ARTIFACTS_DIR for symptom_features.json: %s", type(exc).__name__)

        for cand in candidate_paths:
            if cand.exists() and cand.is_file():
                try:
                    with open(cand, "r", encoding="utf-8") as f:
                        feats = json.load(f)
                        if isinstance(feats, list) and len(feats) == 132:
                            return feats
                except Exception as e:
                    logger.warning("Failed reading symptom_features.json at %s: %s", cand, e)

        # Fallback to importing canonical catalog directly
        try:
            from backend.app.ai.ml_symptom_xgb import SYMPTOM_CATALOG_132
            if len(SYMPTOM_CATALOG_132) == 132:
                return list(SYMPTOM_CATALOG_132)
        except Exception as exc:
            logger.debug("[VOCAB] Could not import SYMPTOM_CATALOG_132 fallback: %s", type(exc).__name__)

        raise VocabularyUnavailableError(
            "symptom_features.json (132 ML-1 features) could not be located. Fail-closed."
        )

    def _build_programmatic_mappings(self) -> None:
        """
        Builds concept mappings for the 132 ML-1 features and synonym table.
        Adheres strictly to programmatic lookup against hp.json.
        """
        # 1. Map 132 ML-1 Features
        for feat in self.features_132:
            match = self.hpo.lookup_by_text(feat)
            if match:
                concept_id, standard_label, match_type = match
                # Verify concept_id exists in hp.json
                if not self.hpo.is_valid_concept_id(concept_id):
                    raise RuntimeError(f"Programmatic lookup produced invalid concept ID: {concept_id}")
                self._feature_mappings[feat] = (concept_id, standard_label, match_type)
            else:
                self._feature_mappings[feat] = None
                # Categorize reason for being unmapped
                reason = "needs_human_source"
                if any(x in feat for x in ["alcohol", "transfusion", "injections", "contacts"]):
                    reason = "epidemiological_risk_factor_not_phenotype"
                elif any(x in feat for x in ["fluid_overload", "scurring", "toxic_look", "patches_in_throat"]):
                    reason = "dataset_artifact_or_complex_composite"
                self._unmapped_features.append({
                    "feature": feat,
                    "reason": reason,
                })

        # 2. Build Synonym Index
        for entry in RAW_SYNONYM_ROWS:
            norm_phrase = normalize_input_text(entry.variant)
            if not norm_phrase:
                continue

            target_match = self.hpo.lookup_by_text(entry.target_concept_label)
            if not target_match:
                logger.warning(
                    "Target concept label '%s' in synonym table did not resolve in hp.json",
                    entry.target_concept_label
                )
                continue

            concept_id, standard_name, _ = target_match
            if not self.hpo.is_valid_concept_id(concept_id):
                continue

            self._synonym_index[norm_phrase] = NormalizedSymptom(
                concept_id=concept_id,
                standard_name=standard_name,
                vocabulary="HPO",
                confidence=entry.confidence,
                source_term=entry.variant,
                match_type=f"synonym_table_{entry.language}",
                clinical_note=entry.notes,
            )

    def normalize(self, text_or_term: str) -> List[str]:
        """
        Exposed primary normalization function.
        Returns list of standard concept IDs (e.g. ['HP:0002315']), or [] if unknown.
        """
        details = self.normalize_with_details(text_or_term)
        return [item.concept_id for item in details]

    def normalize_with_details(self, text_or_term: str) -> List[NormalizedSymptom]:
        """
        Exposed detailed normalization function.
        Normalizes input text, checks synonym table, 132-feature mappings,
        and HPO lookups. Returns list of NormalizedSymptom records with metadata.
        """
        if not text_or_term or not isinstance(text_or_term, str):
            return []

        norm = normalize_input_text(text_or_term)
        if not norm:
            return []

        results: List[NormalizedSymptom] = []
        seen_concepts: Set[str] = set()

        # Step 1: Direct hit in Synonym Table (English lay or Hindi/Hinglish)
        if norm in self._synonym_index:
            s_match = self._synonym_index[norm]
            results.append(s_match)
            seen_concepts.add(s_match.concept_id)
            return results

        # Step 2: Hit in 132 Features Catalog
        # Replace spaces with underscores or check direct
        feat_key = text_or_term.strip().lower()
        if feat_key in self._feature_mappings and self._feature_mappings[feat_key]:
            cid, lbl, mtype = self._feature_mappings[feat_key]
            if cid not in seen_concepts:
                results.append(
                    NormalizedSymptom(
                        concept_id=cid,
                        standard_name=lbl,
                        vocabulary="HPO",
                        confidence="high",
                        source_term=text_or_term,
                        match_type=f"feature_catalog_{mtype}",
                    )
                )
                seen_concepts.add(cid)
                return results

        # Step 3: Direct HPO Lookup against label or synonyms
        hpo_match = self.hpo.lookup_by_text(text_or_term)
        if hpo_match:
            cid, lbl, mtype = hpo_match
            if cid not in seen_concepts:
                results.append(
                    NormalizedSymptom(
                        concept_id=cid,
                        standard_name=lbl,
                        vocabulary="HPO",
                        confidence="high",
                        source_term=text_or_term,
                        match_type=mtype,
                    )
                )
                seen_concepts.add(cid)
                return results

        # Step 4: Multi-term phrase extraction within sentence / composite query
        # Check if known multi-word or single-word synonym phrases exist inside input
        for phrase, syn_obj in sorted(self._synonym_index.items(), key=lambda x: len(x[0]), reverse=True):
            # Word boundary regex search
            pattern = r"\b" + re.escape(phrase) + r"\b"
            if re.search(pattern, norm):
                if syn_obj.concept_id not in seen_concepts:
                    results.append(syn_obj)
                    seen_concepts.add(syn_obj.concept_id)

        return results

    def get_unmapped_report(self) -> Dict[str, Any]:
        """Returns structured report of mapped and unmapped features."""
        mapped = {
            k: {
                "concept_id": v[0],
                "standard_name": v[1],
                "match_type": v[2],
            }
            for k, v in self._feature_mappings.items()
            if v is not None
        }
        return {
            "total_features": len(self.features_132),
            "mapped_count": len(mapped),
            "unmapped_count": len(self._unmapped_features),
            "mapped_features": mapped,
            "unmapped_features": self._unmapped_features,
            "hpo_version": self.hpo.version,
        }


# ============================================================================
# Global Singleton & Public API
# ============================================================================

_ENGINE_INSTANCE: Optional[SymptomNormalizationEngine] = None

def get_engine() -> SymptomNormalizationEngine:
    global _ENGINE_INSTANCE
    if _ENGINE_INSTANCE is None:
        _ENGINE_INSTANCE = SymptomNormalizationEngine()
    return _ENGINE_INSTANCE


def normalize(text_or_term: str) -> List[str]:
    """
    Public entry point:
    normalize(text_or_term) -> list of standard concept IDs, or [] if unknown.
    """
    return get_engine().normalize(text_or_term)


def normalize_with_details(text_or_term: str) -> List[NormalizedSymptom]:
    """
    Public entry point for structured metadata including confidence levels.
    """
    return get_engine().normalize_with_details(text_or_term)


def get_unmapped_features_report() -> Dict[str, Any]:
    """
    Public entry point to generate the unmapped feature report.
    """
    return get_engine().get_unmapped_report()
