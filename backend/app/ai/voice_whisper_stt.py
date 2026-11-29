"""
backend/app/ai/voice_whisper_stt.py
Server-Side Offline Clinical Voice Dictation STT Engine (faster-whisper CTranslate2).

Replaces browser-only Web Speech API dependency with a 100% local, privacy-preserving
medical transcription pipeline supporting English, Hindi, and Hinglish clinical dictation.

Clinical Safety & Fail-Closed Mandates (`AGENTS.md`):
1. Strictly offline (`local_files_only=True`): if the local CTranslate2 model directory
   or `model.bin` is missing/corrupt, fails closed immediately with HTTP 503.
2. Strict audio validation: empty, oversize (>25 MB), or corrupt non-audio payloads
   fail closed with HTTP 400.
3. Silero VAD (`vad_filter=True`) + high `no_speech_prob` guard prevents Whisper
   hallucinations on silent/quiet microphone clips.
4. Human-in-the-loop mandate: transcription NEVER auto-commits a prescription; the
   doctor reviews/edits the transcript before LLM parsing and the 6-Stage Rx Safety Gate.
"""
from __future__ import annotations

import io
import logging
import os
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

import av
import numpy as np
from fastapi import HTTPException, status
from pydantic import BaseModel, Field

from backend.app.ai.job_manager import run_in_cpu_pool

logger = logging.getLogger("ai_hms.ai.voice_whisper_stt")

MAX_AUDIO_BYTES = 25 * 1024 * 1024  # 25 MB cap

INDIAN_CLINICAL_INITIAL_PROMPT = (
    "Clinical prescription dictation: Tab Paracetamol 500mg, Dolo 650, "
    "Azithromycin 500mg OD, Amoxicillin-Clavulanate Augmentin 625mg BD, "
    "Pantoprazole 40mg empty stomach, Metformin 500mg, Amlodipine 5mg, "
    "Cetirizine 10mg, Levocetirizine, Ondansetron 4mg, ORS, PO, IV, IM, "
    "OD, BD, TDS, QID, SOS, HS, mg, ml, subah shaam khane ke baad."
)

VOICE_STT_DISCLAIMER = (
    "Automated clinical speech-to-text draft only. Physician verification and manual "
    "review of all medication names, dosages, and frequencies are mandatory before "
    "passing to the 6-Stage Prescription Safety Gate."
)


class VoiceSTTUnavailableError(HTTPException):
    """Fail-closed HTTP 503 when local faster-whisper model artifacts are missing or invalid."""

    def __init__(self, detail: str = "Server-side Whisper STT model is unavailable because local weights are not loaded."):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )


class InvalidAudioInputError(HTTPException):
    """Fail-closed HTTP 400 when uploaded audio payload is empty, oversize, or unreadable."""

    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
        )


class VoiceTranscriptionResult(BaseModel):
    transcript: str
    detected_language: str
    language_probability: float
    duration_seconds: float
    no_speech_detected: bool
    segments_count: int
    model_version: str = "faster-whisper-small-int8"
    device: str = "cpu"
    human_review_required: bool = True
    clinical_disclaimer: str = VOICE_STT_DISCLAIMER


def _decode_audio_to_16k_mono_float32(audio_bytes: bytes) -> np.ndarray:
    """
    Decodes any ffmpeg/PyAV-supported audio container (WebM/Opus, WAV, MP3, M4A, OGG, FLAC)
    entirely in memory into a 16 kHz mono float32 waveform suitable for faster-whisper.
    Avoids PyAV 17's removed `metadata_errors` kwarg inside faster_whisper.decode_audio.
    """
    resampler = av.audio.resampler.AudioResampler(format="fltp", layout="mono", rate=16000)
    chunks: List[np.ndarray] = []
    with av.open(io.BytesIO(audio_bytes), mode="r") as container:
        audio_streams = [s for s in container.streams if s.type == "audio"]
        if not audio_streams:
            raise ValueError("No audio stream found in uploaded file.")
        for frame in container.decode(audio=0):
            for resampled in resampler.resample(frame):
                arr = resampled.to_ndarray()
                if arr.ndim == 2:
                    arr = arr[0]
                chunks.append(arr.astype(np.float32, copy=False))
        # Flush resampler
        for resampled in resampler.resample(None):
            arr = resampled.to_ndarray()
            if arr.ndim == 2:
                arr = arr[0]
            chunks.append(arr.astype(np.float32, copy=False))

    if not chunks:
        raise ValueError("Decoded audio stream contains zero samples.")
    return np.concatenate(chunks, axis=0)


class WhisperClinicalSTTEngine:
    """
    Thread-safe, lazy-loaded, offline faster-whisper clinical transcription engine.
    Runs in CPU INT8 mode via `run_in_cpu_pool` (0 MB GPU VRAM contention with Ollama/DL-2).
    """

    def __init__(self, model_dir: Optional[Path] = None):
        if model_dir is not None:
            self.model_dir = Path(model_dir)
        else:
            env_dir = os.environ.get("WHISPER_MODEL_DIR")
            if env_dir and env_dir.strip():
                self.model_dir = Path(env_dir.strip())
            else:
                base_dir = Path(__file__).resolve().parent.parent.parent.parent
                self.model_dir = base_dir / "data" / "artifacts" / "whisper_models" / "faster-whisper-small"

        self._lock = threading.Lock()
        self._model: Optional[Any] = None

    def get_readiness_status(self) -> Dict[str, Any]:
        model_bin = self.model_dir / "model.bin"
        exists = model_bin.is_file() and model_bin.stat().st_size > 0
        return {
            "engine": "faster-whisper-small-int8",
            "model_dir": str(self.model_dir),
            "status": "READY" if exists else "UNAVAILABLE",
            "size_bytes": model_bin.stat().st_size if exists else 0,
            "device": "cpu",
            "compute_type": "int8",
        }

    def _ensure_loaded(self) -> Any:
        if self._model is not None:
            return self._model

        with self._lock:
            if self._model is not None:
                return self._model

            model_bin = self.model_dir / "model.bin"
            if not self.model_dir.is_dir() or not model_bin.is_file() or model_bin.stat().st_size == 0:
                raise VoiceSTTUnavailableError(
                    "Server-side Whisper STT is unavailable because verified local CTranslate2 weights are missing."
                )
            try:
                from faster_whisper import WhisperModel

                self._model = WhisperModel(
                    str(self.model_dir),
                    device="cpu",
                    compute_type="int8",
                    local_files_only=True,
                )
                logger.info("[STT] Loaded offline faster-whisper-small (CPU INT8) from %s", self.model_dir)
                return self._model
            except VoiceSTTUnavailableError:
                raise
            except Exception as exc:
                logger.error("[STT] Failed loading faster-whisper model: %s", type(exc).__name__)
                raise VoiceSTTUnavailableError(
                    f"Server-side Whisper STT failed to load local model ({type(exc).__name__})."
                ) from exc

    def transcribe_sync(
        self,
        audio_bytes: bytes,
        filename: str = "dictation.webm",
        language: Optional[str] = None,
    ) -> VoiceTranscriptionResult:
        if not audio_bytes or len(audio_bytes) == 0:
            raise InvalidAudioInputError("INVALID_AUDIO_INPUT: Uploaded audio file is empty.")
        if len(audio_bytes) > MAX_AUDIO_BYTES:
            raise InvalidAudioInputError("INVALID_AUDIO_INPUT: Audio file exceeds 25 MB limit.")

        model = self._ensure_loaded()

        try:
            audio_waveform = _decode_audio_to_16k_mono_float32(audio_bytes)
            clean_lang = language.strip().lower() if language and language.strip() else None
            if clean_lang == "auto":
                clean_lang = None

            segments_iter, info = model.transcribe(
                audio_waveform,
                language=clean_lang,
                initial_prompt=INDIAN_CLINICAL_INITIAL_PROMPT,
                beam_size=3,
                vad_filter=True,
                vad_parameters={"min_silence_duration_ms": 500},
                condition_on_previous_text=False,
            )

            accepted_texts: List[str] = []
            for seg in segments_iter:
                # Guard against Whisper silence hallucinations
                if getattr(seg, "no_speech_prob", 0.0) > 0.85 and getattr(seg, "avg_logprob", 0.0) < -1.0:
                    continue
                txt = (seg.text or "").strip()
                if txt:
                    accepted_texts.append(txt)

            transcript = " ".join(accepted_texts).strip()
            return VoiceTranscriptionResult(
                transcript=transcript,
                detected_language=str(getattr(info, "language", clean_lang or "unknown")),
                language_probability=round(float(getattr(info, "language_probability", 0.0)), 4),
                duration_seconds=round(float(getattr(info, "duration", len(audio_waveform) / 16000.0)), 2),
                no_speech_detected=len(transcript) == 0,
                segments_count=len(accepted_texts),
                model_version="faster-whisper-small-int8",
                device="cpu",
            )
        except (VoiceSTTUnavailableError, InvalidAudioInputError):
            raise
        except Exception as exc:
            logger.warning("[STT] Audio decode/transcription rejected: %s", type(exc).__name__)
            raise InvalidAudioInputError(
                f"INVALID_AUDIO_INPUT: Unable to decode or transcribe uploaded audio ({type(exc).__name__})."
            ) from exc


# Singleton engine
whisper_stt_engine = WhisperClinicalSTTEngine()


async def transcribe_clinical_audio_async(
    audio_bytes: bytes,
    filename: str = "dictation.webm",
    language: Optional[str] = None,
) -> VoiceTranscriptionResult:
    return await run_in_cpu_pool(
        whisper_stt_engine.transcribe_sync,
        audio_bytes=audio_bytes,
        filename=filename,
        language=language,
    )
