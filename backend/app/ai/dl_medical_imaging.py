"""
Multi-Modality Medical Imaging Clinical Screening Engine (DL-2 / Oncology & Multi-Pathology)

Supports 3 distinct, real, open-weight pretrained clinical imaging modalities:
1. `chest_xray`  — TorchXRayVision DenseNet121 (`densenet121-res224-all`), 18 thoracic
                   pathologies (incl. Lung Mass, Nodule, Lung Lesion, Pneumothorax,
                   Effusion, Cardiomegaly, Edema, Pneumonia, Consolidation, Fibrosis, Fracture).
2. `skin_cancer` — ViT-Base fine-tuned on HAM10000 / ISIC 7-class dermoscopy
                   (Melanoma, Basal Cell Carcinoma, Actinic Keratoses, Benign Keratosis,
                   Melanocytic Nevi, Dermatofibroma, Vascular Lesions).
3. `brain_mri`   — Swin Transformer fine-tuned on 4-class Brain Tumor MRI
                   (Glioma Tumor, Meningioma Tumor, Pituitary Tumor, No Tumor).

NON-NEGOTIABLE CLINICAL SAFETY RULES:
- Output is ALWAYS "possible findings + urgency + specialist referral", NEVER a confirmed diagnosis.
- Fail-closed HTTP 503 if any local checkpoint or metadata is missing, corrupt, or uninitialized.
  Never downloads weights at request time (`local_files_only=True`) and never uses random weights.
- Fail-closed HTTP 400 on missing, empty, or corrupt image bytes or unsupported modality.
- Computes genuine mathematical Grad-CAM (Chest X-Ray) or input-gradient saliency overlays
  (Skin Cancer ViT / Brain MRI Swin). Never fabricates heatmaps.
"""
from __future__ import annotations

import base64
import io
import json
import logging
import os
import threading
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple

import numpy as np
from fastapi import HTTPException, status
from PIL import Image
from pydantic import BaseModel, Field

logger = logging.getLogger("ai_hms.ai.dl_medical_imaging")

SupportedModality = Literal["chest_xray", "skin_cancer", "brain_mri"]
SUPPORTED_MODALITIES: Tuple[str, ...] = ("chest_xray", "skin_cancer", "brain_mri")

CLINICAL_DISCLAIMER = (
    "AI-assisted visual screening only — reports possible radiological or dermatological "
    "findings and urgency, NOT a confirmed medical or cancer diagnosis. Specialist physician "
    "review and clinical/histopathological confirmation are mandatory."
)

# Urgency & clinical taxonomy metadata
CHEST_EMERGENCY_PATHOLOGIES = {"Pneumothorax"}
CHEST_ONCOLOGY_SUSPICION_PATHOLOGIES = {"Mass", "Nodule", "Lung Lesion"}
CHEST_URGENT_PATHOLOGIES = {
    "Edema",
    "Effusion",
    "Pneumonia",
    "Consolidation",
    "Cardiomegaly",
    "Fracture",
    "Enlarged Cardiomediastinum",
}

SKIN_LABEL_META: Dict[str, Dict[str, str]] = {
    "melanoma": {
        "display_name": "Possible Melanoma (Malignant Skin Lesion)",
        "category": "MALIGNANT_ONCOLOGY_SUSPICION",
        "urgency": "URGENT_ONCOLOGY_REFERRAL",
        "referral": "Urgent Dermatology & Surgical Oncology evaluation with excisional biopsy.",
    },
    "basal_cell_carcinoma": {
        "display_name": "Possible Basal Cell Carcinoma (BCC)",
        "category": "MALIGNANT_ONCOLOGY_SUSPICION",
        "urgency": "URGENT_ONCOLOGY_REFERRAL",
        "referral": "Prompt Dermatology evaluation and tissue biopsy for definitive histopathology.",
    },
    "actinic_keratoses": {
        "display_name": "Possible Actinic Keratosis / Intraepithelial Carcinoma (Pre-malignant)",
        "category": "PREMALIGNANT_SUSPICION",
        "urgency": "URGENT",
        "referral": "Dermatology review recommended to rule out squamous cell carcinoma progression.",
    },
    "benign_keratosis-like_lesions": {
        "display_name": "Possible Benign Keratosis-like Lesion",
        "category": "BENIGN_PATTERN",
        "urgency": "ROUTINE",
        "referral": "Routine Dermatology review if lesion changes in size, border, or color.",
    },
    "melanocytic_nevi": {
        "display_name": "Possible Melanocytic Nevus (Benign Mole Pattern)",
        "category": "BENIGN_PATTERN",
        "urgency": "ROUTINE",
        "referral": "Routine monitoring (ABCDE criteria); seek review if evolving.",
    },
    "dermatofibroma": {
        "display_name": "Possible Dermatofibroma",
        "category": "BENIGN_PATTERN",
        "urgency": "ROUTINE",
        "referral": "Routine Dermatology follow-up as clinically indicated.",
    },
    "vascular_lesions": {
        "display_name": "Possible Vascular Skin Lesion",
        "category": "BENIGN_PATTERN",
        "urgency": "ROUTINE",
        "referral": "Routine Dermatology evaluation if bleeding or symptomatic.",
    },
}

BRAIN_LABEL_META: Dict[str, Dict[str, str]] = {
    "glioma_tumor": {
        "display_name": "Possible Glioma-Pattern Intracranial Mass",
        "category": "MALIGNANT_ONCOLOGY_SUSPICION",
        "urgency": "URGENT_ONCOLOGY_REFERRAL",
        "referral": "Urgent Neurosurgery & Neuro-Oncology review with contrast-enhanced MRI and biopsy.",
    },
    "meningioma_tumor": {
        "display_name": "Possible Meningioma-Pattern Extra-Axial Mass",
        "category": "ONCOLOGY_SUSPICION",
        "urgency": "URGENT_ONCOLOGY_REFERRAL",
        "referral": "Prompt Neurosurgery & Neuroradiology review to assess mass effect and management.",
    },
    "pituitary_tumor": {
        "display_name": "Possible Pituitary-Region Adenoma / Mass",
        "category": "ONCOLOGY_SUSPICION",
        "urgency": "URGENT_ONCOLOGY_REFERRAL",
        "referral": "Prompt Endocrinology, Ophthalmology (visual fields), and Neurosurgery consultation.",
    },
    "no_tumor": {
        "display_name": "No Obvious Tumor Pattern Detected",
        "category": "NO_MASS_DETECTED",
        "urgency": "ROUTINE",
        "referral": "Correlate with clinical neurology exam and official Radiologist report.",
    },
}


class MedicalImagingModelUnavailableError(HTTPException):
    """Fail-closed HTTP 503 when local pretrained weights are missing or invalid."""

    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )


class InvalidMedicalImageError(HTTPException):
    """Fail-closed HTTP 400 when image bytes or modality are invalid."""

    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
        )


class ImagingFinding(BaseModel):
    finding: str
    raw_label: str
    score: float = Field(..., description="Clinician-only model confidence score (0.0-1.0); never display to patients.")
    category: str
    significance: str


class MultiModalityImagingResult(BaseModel):
    modality: str
    possible_primary_finding: str
    urgency: str
    recommended_specialist_action: str
    possible_findings: List[ImagingFinding]
    patient_safe_summary: str
    clinical_disclaimer: str = CLINICAL_DISCLAIMER
    heatmap_base64: Optional[str] = None
    heatmap_method: Optional[str] = None
    model_source: str
    device: str
    synthetic_fallback: bool = False


def _render_jet_overlay(pil_img: Image.Image, heatmap_2d: np.ndarray, size: int = 224) -> str:
    """Blends a normalized [0, 1] 2D activation/saliency map onto the resized RGB image as PNG base64."""
    cam = np.nan_to_num(heatmap_2d.astype(np.float32), nan=0.0, posinf=0.0, neginf=0.0)
    cam = np.maximum(cam, 0.0)
    cmax = float(cam.max())
    if cmax > 1e-8:
        cam = cam / cmax

    r = np.clip(1.5 - np.abs(4.0 * cam - 3.0), 0.0, 1.0)
    g = np.clip(1.5 - np.abs(4.0 * cam - 2.0), 0.0, 1.0)
    b = np.clip(1.5 - np.abs(4.0 * cam - 1.0), 0.0, 1.0)
    rgb = (np.stack([r, g, b], axis=-1) * 255).astype(np.uint8)

    cam_pil = Image.fromarray(rgb).resize((size, size), Image.Resampling.BILINEAR)
    orig_resized = pil_img.resize((size, size)).convert("RGB")
    blended = Image.blend(orig_resized, cam_pil, alpha=0.45)

    buf = io.BytesIO()
    blended.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def _build_patient_safe_summary(modality: str, urgency: str, primary_finding: str) -> str:
    """Generates a patient-safe summary containing ZERO percentages or raw probabilities."""
    if urgency == "EMERGENCY":
        return (
            "Urgent imaging pattern flagged for immediate emergency physician review. "
            "Please proceed to the Emergency Department or consult your treating doctor immediately."
        )
    if urgency == "URGENT_ONCOLOGY_REFERRAL":
        return (
            f"Screening review flagged a possible finding ({primary_finding}) that warrants "
            "prompt specialist evaluation. This is not a confirmed diagnosis; please follow up "
            "promptly with your doctor for confirmatory testing."
        )
    if urgency == "URGENT":
        return (
            f"Screening review noted a possible finding ({primary_finding}) that should be "
            "reviewed promptly by a physician. This is not a confirmed diagnosis."
        )
    return (
        "No urgent high-risk pattern was flagged by automated screening. "
        "Please review the official specialist report with your doctor."
    )


class MultiModalityImagingEngine:
    """
    Thread-safe, lazy-loaded, strictly offline & fail-closed multi-modality medical
    imaging engine supporting Chest X-Ray (18 pathologies), Skin Cancer (7 ISIC classes),
    and Brain Tumor MRI (4 neuro-oncology classes).
    """

    def __init__(self, artifacts_root: Optional[Path] = None):
        if artifacts_root is not None:
            self.artifacts_root = Path(artifacts_root)
        else:
            env_dir = os.environ.get("IMAGING_MODELS_DIR")
            if env_dir and env_dir.strip():
                self.artifacts_root = Path(env_dir.strip())
            else:
                base_dir = Path(__file__).resolve().parent.parent.parent.parent
                self.artifacts_root = base_dir / "data" / "artifacts" / "imaging_models"

        self._lock = threading.Lock()
        self._device: Optional[Any] = None
        self._loaded: Dict[str, Any] = {}

    def _get_device(self) -> Any:
        if self._device is None:
            import torch
            self._device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        return self._device

    def _modality_dir(self, modality: str) -> Path:
        if modality == "chest_xray":
            return self.artifacts_root / "chest_xray_18"
        if modality == "skin_cancer":
            return self.artifacts_root / "skin_cancer"
        if modality == "brain_mri":
            return self.artifacts_root / "brain_mri"
        raise InvalidMedicalImageError(
            f"UNSUPPORTED_MODALITY: '{modality}'. Supported modalities: {', '.join(SUPPORTED_MODALITIES)}."
        )

    def _validate_image_bytes(self, image_bytes: bytes) -> Image.Image:
        if not image_bytes or len(image_bytes) == 0:
            raise InvalidMedicalImageError("INVALID_IMAGE_INPUT: Image payload is empty.")
        try:
            img = Image.open(io.BytesIO(image_bytes))
            img.verify()
            return Image.open(io.BytesIO(image_bytes)).convert("RGB")
        except Exception as exc:
            raise InvalidMedicalImageError(
                f"INVALID_IMAGE_INPUT: Corrupt or unreadable image bytes ({type(exc).__name__})."
            ) from exc

    def _load_chest_xray(self) -> Tuple[Any, Dict[str, Any]]:
        import torch
        import torchxrayvision as xrv

        mdir = self._modality_dir("chest_xray")
        weights_file = mdir / "densenet121_res224_all_state_dict.pt"
        meta_file = mdir / "model_meta.json"
        if not weights_file.is_file() or weights_file.stat().st_size == 0 or not meta_file.is_file():
            raise MedicalImagingModelUnavailableError(
                "18-pathology Chest X-Ray model is unavailable because verified local weights are not loaded."
            )
        try:
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
            device = self._get_device()
            model = xrv.models.DenseNet(weights=None)
            state_dict = torch.load(str(weights_file), map_location=device, weights_only=True)
            if "op_threshs" in state_dict:
                model.register_buffer("op_threshs", torch.zeros_like(state_dict["op_threshs"]))
            model.load_state_dict(state_dict, strict=True)
            model.pathologies = list(meta["pathologies"])
            for p in model.parameters():
                p.requires_grad = False
            model.eval()
            model.to(device)
            return model, meta
        except MedicalImagingModelUnavailableError:
            raise
        except Exception as exc:
            logger.error("[DL-2] Failed loading chest_xray_18 weights: %s", type(exc).__name__)
            raise MedicalImagingModelUnavailableError(
                "18-pathology Chest X-Ray model failed strict checkpoint validation."
            ) from exc

    def _load_hf_model(self, modality: str) -> Tuple[Any, Any, Dict[str, Any]]:
        from transformers import AutoImageProcessor, AutoModelForImageClassification

        mdir = self._modality_dir(modality)
        meta_file = mdir / "model_meta.json"
        config_file = mdir / "config.json"
        has_weights = (mdir / "model.safetensors").is_file() or (mdir / "pytorch_model.bin").is_file()
        if not meta_file.is_file() or not config_file.is_file() or not has_weights:
            raise MedicalImagingModelUnavailableError(
                f"Medical imaging model '{modality}' is unavailable because verified local weights are not loaded."
            )
        try:
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
            device = self._get_device()
            processor = AutoImageProcessor.from_pretrained(str(mdir), local_files_only=True)
            model = AutoModelForImageClassification.from_pretrained(str(mdir), local_files_only=True)
            for p in model.parameters():
                p.requires_grad = False
            model.eval()
            model.to(device)
            return model, processor, meta
        except MedicalImagingModelUnavailableError:
            raise
        except Exception as exc:
            logger.error("[DL-2] Failed loading %s HF model: %s", modality, type(exc).__name__)
            raise MedicalImagingModelUnavailableError(
                f"Medical imaging model '{modality}' failed strict local checkpoint loading."
            ) from exc

    def _ensure_loaded(self, modality: str) -> Any:
        if modality not in SUPPORTED_MODALITIES:
            raise InvalidMedicalImageError(
                f"UNSUPPORTED_MODALITY: '{modality}'. Supported: {', '.join(SUPPORTED_MODALITIES)}."
            )
        if modality in self._loaded:
            return self._loaded[modality]
        with self._lock:
            if modality in self._loaded:
                return self._loaded[modality]
            if modality == "chest_xray":
                self._loaded[modality] = self._load_chest_xray()
            else:
                self._loaded[modality] = self._load_hf_model(modality)
            return self._loaded[modality]

    def get_modalities_status(self) -> List[Dict[str, Any]]:
        statuses: List[Dict[str, Any]] = []
        for mod in SUPPORTED_MODALITIES:
            mdir = self._modality_dir(mod)
            meta_file = mdir / "model_meta.json"
            ready = False
            meta: Dict[str, Any] = {}
            if meta_file.is_file():
                try:
                    meta = json.loads(meta_file.read_text(encoding="utf-8"))
                    if mod == "chest_xray":
                        ready = (mdir / "densenet121_res224_all_state_dict.pt").is_file()
                    else:
                        ready = (mdir / "model.safetensors").is_file() or (mdir / "pytorch_model.bin").is_file()
                except Exception:
                    ready = False
            statuses.append(
                {
                    "modality": mod,
                    "status": "READY" if ready else "UNAVAILABLE",
                    "source": meta.get("source", "unconfigured"),
                    "num_classes": meta.get("num_classes", 0),
                    "classes": (
                        meta.get("pathologies")
                        if mod == "chest_xray"
                        else list((meta.get("id2label") or {}).values())
                    ),
                }
            )
        return statuses

    def _run_chest_xray(self, pil_img: Image.Image, generate_heatmap: bool) -> MultiModalityImagingResult:
        import torch

        model, meta = self._ensure_loaded("chest_xray")
        device = self._get_device()

        # TorchXRayVision standard preprocessing: grayscale in [-1024, 1024], 224x224
        gray = np.asarray(pil_img.convert("L").resize((224, 224), Image.Resampling.BILINEAR), dtype=np.float32)
        norm = (2.0 * (gray / 255.0) - 1.0) * 1024.0
        inp = torch.from_numpy(norm).unsqueeze(0).unsqueeze(0).to(device)  # [1, 1, 224, 224]

        activations: List[Any] = []
        gradients: List[Any] = []
        target_layer = model.features.denseblock4.denselayer16.conv2
        fwd_h = bwd_h = None
        heatmap_b64: Optional[str] = None

        try:
            if generate_heatmap:
                inp.requires_grad_(True)
                fwd_h = target_layer.register_forward_hook(lambda m, i, o: activations.append(o))
                bwd_h = target_layer.register_full_backward_hook(lambda m, gi, go: gradients.append(go[0]))
                preds = model(inp)[0]
                top_idx = int(torch.argmax(preds).item())
                model.zero_grad()
                preds[top_idx].backward(retain_graph=False)
            else:
                with torch.no_grad():
                    preds = model(inp)[0]

            scores = preds.detach().cpu().numpy().tolist()

            if generate_heatmap and activations and gradients:
                grad = gradients[0].detach().float().cpu().numpy()[0]
                act = activations[0].detach().float().cpu().numpy()[0]
                weights = np.mean(grad, axis=(1, 2))
                cam = np.tensordot(weights, act, axes=(0, 0))
                heatmap_b64 = _render_jet_overlay(pil_img, cam, size=224)
        finally:
            if fwd_h is not None:
                fwd_h.remove()
            if bwd_h is not None:
                bwd_h.remove()

        pathologies: List[str] = list(model.pathologies)
        ranked = sorted(zip(pathologies, scores), key=lambda x: x[1], reverse=True)

        findings: List[ImagingFinding] = []
        urgency = "ROUTINE"
        referral = "Correlate with clinical exam and formal Radiologist interpretation."

        for label, sc in ranked[:8]:
            sc_f = round(float(sc), 4)
            if label in CHEST_EMERGENCY_PATHOLOGIES:
                cat = "EMERGENCY_THORACIC"
            elif label in CHEST_ONCOLOGY_SUSPICION_PATHOLOGIES:
                cat = "ONCOLOGY_SUSPICION"
            elif label in CHEST_URGENT_PATHOLOGIES:
                cat = "ACUTE_CARDIOPULMONARY"
            else:
                cat = "THORACIC_FINDING"

            sig = "HIGH" if sc_f >= 0.55 else ("MODERATE" if sc_f >= 0.35 else "LOW")
            findings.append(
                ImagingFinding(
                    finding=f"Possible {label.replace('_', ' ')}",
                    raw_label=label,
                    score=sc_f,
                    category=cat,
                    significance=sig,
                )
            )

        # Determine highest urgency across active findings (>= 0.50)
        active = {lbl: sc for lbl, sc in ranked if sc >= 0.50}
        if any(p in active for p in CHEST_EMERGENCY_PATHOLOGIES):
            urgency = "EMERGENCY"
            referral = "Immediate Emergency Casualty & Thoracic/Pulmonology assessment (rule out Pneumothorax)."
        elif any(p in active for p in CHEST_ONCOLOGY_SUSPICION_PATHOLOGIES):
            urgency = "URGENT_ONCOLOGY_REFERRAL"
            referral = "Urgent Pulmonology & Thoracic Oncology review with contrast CT Chest recommended."
        elif any(p in active for p in CHEST_URGENT_PATHOLOGIES):
            urgency = "URGENT"
            referral = "Prompt Physician / Pulmonology / Cardiology evaluation recommended."

        primary_label, primary_score = ranked[0]
        primary_finding = (
            f"Possible {primary_label.replace('_', ' ')}"
            if primary_score >= 0.40
            else "No Dominant Acute Thoracic Abnormality Flagged"
        )

        return MultiModalityImagingResult(
            modality="chest_xray",
            possible_primary_finding=primary_finding,
            urgency=urgency,
            recommended_specialist_action=referral,
            possible_findings=findings,
            patient_safe_summary=_build_patient_safe_summary("chest_xray", urgency, primary_finding),
            heatmap_base64=heatmap_b64,
            heatmap_method="Grad-CAM (DenseNet121 denseblock4.denselayer16.conv2)" if heatmap_b64 else None,
            model_source=str(meta.get("source", "torchxrayvision")),
            device=str(device),
        )

    def _run_hf_classifier(
        self,
        modality: str,
        pil_img: Image.Image,
        label_meta: Dict[str, Dict[str, str]],
        generate_heatmap: bool,
    ) -> MultiModalityImagingResult:
        import torch

        model, processor, meta = self._ensure_loaded(modality)
        device = self._get_device()

        inputs = processor(images=pil_img, return_tensors="pt")
        pixel_values = inputs["pixel_values"].to(device)
        heatmap_b64: Optional[str] = None

        if generate_heatmap:
            pixel_values.requires_grad_(True)
            outputs = model(pixel_values=pixel_values)
            logits = outputs.logits
            probs = torch.softmax(logits, dim=-1)[0]
            top_idx = int(torch.argmax(probs).item())
            model.zero_grad()
            logits[0, top_idx].backward(retain_graph=False)

            # Genuine input-gradient saliency map averaged across RGB channels
            grad_abs = pixel_values.grad.detach().abs().float().cpu().numpy()[0]  # [3, H, W]
            sal = np.mean(grad_abs, axis=0)
            heatmap_b64 = _render_jet_overlay(pil_img, sal, size=224)
        else:
            with torch.no_grad():
                logits = model(pixel_values=pixel_values).logits
                probs = torch.softmax(logits, dim=-1)[0]

        prob_list = probs.detach().cpu().numpy().tolist()
        id2label = {int(k): str(v) for k, v in model.config.id2label.items()}
        ranked = sorted(
            [(id2label[i], float(p)) for i, p in enumerate(prob_list)],
            key=lambda x: x[1],
            reverse=True,
        )

        findings: List[ImagingFinding] = []
        for raw_lbl, sc in ranked:
            info = label_meta.get(
                raw_lbl.lower(),
                {
                    "display_name": f"Possible {raw_lbl.replace('_', ' ').title()}",
                    "category": "SCREENING_FINDING",
                    "urgency": "ROUTINE",
                    "referral": "Specialist clinical review recommended.",
                },
            )
            sig = "HIGH" if sc >= 0.50 else ("MODERATE" if sc >= 0.20 else "LOW")
            findings.append(
                ImagingFinding(
                    finding=info["display_name"],
                    raw_label=raw_lbl,
                    score=round(sc, 4),
                    category=info["category"],
                    significance=sig,
                )
            )

        top_raw, _ = ranked[0]
        top_info = label_meta.get(
            top_raw.lower(),
            {
                "display_name": f"Possible {top_raw.replace('_', ' ').title()}",
                "urgency": "ROUTINE",
                "referral": "Specialist clinical review recommended.",
            },
        )
        urgency = top_info["urgency"]
        referral = top_info["referral"]
        primary_finding = top_info["display_name"]

        return MultiModalityImagingResult(
            modality=modality,
            possible_primary_finding=primary_finding,
            urgency=urgency,
            recommended_specialist_action=referral,
            possible_findings=findings,
            patient_safe_summary=_build_patient_safe_summary(modality, urgency, primary_finding),
            heatmap_base64=heatmap_b64,
            heatmap_method="Input-Gradient Saliency Map (backpropagated top-class logit)" if heatmap_b64 else None,
            model_source=str(meta.get("source", modality)),
            device=str(device),
        )

    def analyze(
        self,
        modality: str,
        image_bytes: bytes,
        generate_heatmap: bool = True,
    ) -> MultiModalityImagingResult:
        if modality not in SUPPORTED_MODALITIES:
            raise InvalidMedicalImageError(
                f"UNSUPPORTED_MODALITY: '{modality}'. Supported modalities: {', '.join(SUPPORTED_MODALITIES)}."
            )
        pil_img = self._validate_image_bytes(image_bytes)
        if modality == "chest_xray":
            return self._run_chest_xray(pil_img, generate_heatmap=generate_heatmap)
        if modality == "skin_cancer":
            return self._run_hf_classifier("skin_cancer", pil_img, SKIN_LABEL_META, generate_heatmap=generate_heatmap)
        return self._run_hf_classifier("brain_mri", pil_img, BRAIN_LABEL_META, generate_heatmap=generate_heatmap)


# Singleton instance
multi_modality_imaging_engine = MultiModalityImagingEngine()


async def analyze_medical_image_async(
    modality: str,
    image_bytes: bytes,
    generate_heatmap: bool = True,
) -> MultiModalityImagingResult:
    import asyncio
    return await asyncio.to_thread(
        multi_modality_imaging_engine.analyze,
        modality=modality,
        image_bytes=image_bytes,
        generate_heatmap=generate_heatmap,
    )
