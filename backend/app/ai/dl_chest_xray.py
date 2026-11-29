"""
DenseNet121 Chest X-Ray Clinical Classifier (Production Hardened — DL-001)
Architecture: DenseNet121 with 2-class linear output head.
Classes: [NORMAL, PNEUMONIA]

SECURITY & CLINICAL SAFETY MANDATE (DL-001):
1. Never initialize or run inference with untrained, uninitialized, or random weights.
2. Missing, empty, corrupt, or incompatible checkpoints must FAIL CLOSED immediately with
   HTTP 503 (ChestXRayModelUnavailableError) and exact message:
   "Chest X-ray analysis is currently unavailable because the trained model is not loaded."
3. Synthetic image generation or fallback radiograph synthesis in clinical paths is strictly prohibited.
   Missing or empty image inputs must return HTTP 400 (InvalidImageInputError).
4. Grad-CAM must compute genuine mathematical gradients against the loaded model.
   Artificial, fallback, or fabricated heatmaps are strictly forbidden.
"""

from __future__ import annotations

import base64
import io
import logging
import os
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from PIL import Image
from pydantic import BaseModel, Field

try:
    from backend.scripts.download_all_datasets import (
        extract_patient_id,
    )
    def extract_patient_id_from_filename(filename: Any) -> str:
        return extract_patient_id(Path(filename))
except ImportError:
    def extract_patient_id_from_filename(filename: Any) -> str:  # type: ignore[assignment]
        return Path(filename).stem.split("_")[0]


def build_patient_disjoint_split(root_or_files: Any, seed: int = 42) -> Dict[str, Any]:
    """
    Builds patient-disjoint train/val/test splits preventing data leakage across subsets.
    Supports either a directory Path or an existing list/sequence of image file Paths.
    """
    import pandas as pd
    if isinstance(root_or_files, (list, tuple, set)):
        jpeg_files = sorted(Path(p) for p in root_or_files if Path(p).suffix.lower() in {".jpeg", ".jpg"})
    else:
        root = Path(root_or_files)
        jpeg_files = sorted(
            path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in {".jpeg", ".jpg"}
        )

    patient_to_files: Dict[str, List[Path]] = {}
    for path in jpeg_files:
        patient_to_files.setdefault(extract_patient_id_from_filename(path), []).append(path)

    patients = sorted(patient_to_files)
    rng = pd.Series(range(len(patients))).sample(frac=1.0, random_state=seed).astype(int).tolist()
    shuffled = [patients[index] for index in rng]
    total_patients = len(shuffled)
    n_train = max(1, int(round(total_patients * 0.80)))
    n_val = max(1, int(round(total_patients * 0.10)))
    if n_train + n_val >= total_patients:
        n_train = max(1, total_patients - 2)
        n_val = 1

    train_patients = set(shuffled[:n_train])
    val_patients = set(shuffled[n_train : n_train + n_val])
    test_patients = set(shuffled[n_train + n_val :])

    return {
        "train": [f for p in train_patients for f in patient_to_files[p]],
        "val": [f for p in val_patients for f in patient_to_files[p]],
        "test": [f for p in test_patients for f in patient_to_files[p]],
        "patient_counts": {
            "train": len(train_patients),
            "val": len(val_patients),
            "test": len(test_patients),
        },
    }

logger = logging.getLogger("ai_hms.ai.dl_chest_xray")

# DL-001 exact error message requirement
MODEL_UNAVAILABLE_MESSAGE = "Chest X-ray analysis is currently unavailable because the trained model is not loaded."
INVALID_IMAGE_MESSAGE = "INVALID_IMAGE_INPUT: Valid image input is required. Empty input or synthetic fallback is prohibited in clinical inference."


class ChestXRayModelUnavailableError(HTTPException):
    """Raised when the chest X-ray model checkpoint is missing, corrupt, incompatible, or uninitialized."""
    def __init__(self, detail: str = MODEL_UNAVAILABLE_MESSAGE):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )


class InvalidImageInputError(HTTPException):
    """Raised when the input image is missing, empty, invalid, or cannot be processed."""
    def __init__(self, detail: str = INVALID_IMAGE_MESSAGE):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
        )


# Global class mapping for CheXNet binary pneumonia screening
CHEST_XRAY_CLASSES = ["NORMAL", "PNEUMONIA"]


class FindingItem(BaseModel):
    finding: str
    probability: float
    significance: str


class DL1ChestXRayOutput(BaseModel):
    prediction: str
    confidence: float
    probabilities: Dict[str, float]
    findings: List[FindingItem]
    overlay_path: Optional[str] = None
    gradcam_base64: Optional[str] = None
    model_version: str
    device: str
    synthetic_fallback: bool = False

    # Backwards-compatible aliases
    predicted_label: Optional[str] = None
    pneumonia_probability: Optional[float] = None
    normal_probability: Optional[float] = None
    primary_activation_quadrant: Optional[str] = None
    heatmap_overlay_path: Optional[str] = None


def validate_and_load_checkpoint(
    weights_path: Path,
    device: Any,
) -> Any:
    """
    Strictly validates and loads a DenseNet121 checkpoint file.
    Enforces:
    - Path existence and non-zero size
    - Safe torch.load with weights_only=True
    - Exact architectural parameter compatibility (strict=True)
    - Rejects missing classifier parameters, corrupted weights, or mismatched shapes
    - Freezes weights and sets model to eval() mode

    Raises:
        ChestXRayModelUnavailableError: On any validation or loading failure.
    """
    import torch
    import torchvision.models as models

    if not weights_path.exists():
        logger.error("[DL-001] Checkpoint file does not exist")
        raise ChestXRayModelUnavailableError(MODEL_UNAVAILABLE_MESSAGE)

    file_size = weights_path.stat().st_size
    if file_size == 0:
        logger.error("[DL-001] Checkpoint file is empty (0 bytes)")
        raise ChestXRayModelUnavailableError(MODEL_UNAVAILABLE_MESSAGE)

    # Instantiate uninitialized DenseNet-121 architecture to receive state_dict
    try:
        model = models.densenet121(weights=None)
        in_features = model.classifier.in_features
        model.classifier = torch.nn.Linear(in_features, len(CHEST_XRAY_CLASSES))
    except Exception as exc:
        logger.error("[DL-001] Failed to construct DenseNet121 architecture: %s", type(exc).__name__)
        raise ChestXRayModelUnavailableError(MODEL_UNAVAILABLE_MESSAGE) from exc

    # Load checkpoint safely
    try:
        checkpoint = torch.load(
            str(weights_path),
            map_location=device,
            weights_only=True,
        )
    except Exception as exc:
        logger.error("[DL-001] Failed to read checkpoint bytes: %s", type(exc).__name__)
        raise ChestXRayModelUnavailableError(MODEL_UNAVAILABLE_MESSAGE) from exc

    # Extract state_dict if checkpoint was packaged as a bundle dict
    if isinstance(checkpoint, dict):
        if "state_dict" in checkpoint:
            state_dict = checkpoint["state_dict"]
        elif "model_state_dict" in checkpoint:
            state_dict = checkpoint["model_state_dict"]
        else:
            state_dict = checkpoint
    else:
        logger.error(f"[DL-001] Checkpoint is not a valid state dictionary: type={type(checkpoint)}")
        raise ChestXRayModelUnavailableError(MODEL_UNAVAILABLE_MESSAGE)

    # Clean potential DataParallel prefix 'module.'
    cleaned_state_dict = {}
    for k, v in state_dict.items():
        key = k[7:] if k.startswith("module.") else k
        cleaned_state_dict[key] = v

    # Verify classifier shape matches [2, 1024] and [2]
    if "classifier.weight" not in cleaned_state_dict or "classifier.bias" not in cleaned_state_dict:
        logger.error("[DL-001] Checkpoint missing required classifier parameters ('classifier.weight', 'classifier.bias')")
        raise ChestXRayModelUnavailableError(MODEL_UNAVAILABLE_MESSAGE)

    cw = cleaned_state_dict["classifier.weight"]
    cb = cleaned_state_dict["classifier.bias"]
    if hasattr(cw, "shape") and tuple(cw.shape) != (2, in_features):
        logger.error(f"[DL-001] Checkpoint classifier.weight shape mismatch: expected (2, {in_features}), got {tuple(cw.shape)}")
        raise ChestXRayModelUnavailableError(MODEL_UNAVAILABLE_MESSAGE)
    if hasattr(cb, "shape") and tuple(cb.shape) != (2,):
        logger.error(f"[DL-001] Checkpoint classifier.bias shape mismatch: expected (2,), got {tuple(cb.shape)}")
        raise ChestXRayModelUnavailableError(MODEL_UNAVAILABLE_MESSAGE)

    # Load with strict=True: rejects missing or unexpected keys
    try:
        model.load_state_dict(cleaned_state_dict, strict=True)
    except Exception as exc:
        logger.error("[DL-001] Strict state_dict loading failed: %s", type(exc).__name__)
        raise ChestXRayModelUnavailableError(MODEL_UNAVAILABLE_MESSAGE) from exc

    # Freeze parameters and set eval mode
    for param in model.parameters():
        param.requires_grad = False
    model.eval()
    model.to(device)

    logger.info("[DL-001] Successfully validated and loaded chest X-ray checkpoint")
    return model


class DL1ChestXRayEngine:
    """
    Production-Hardened DenseNet121 Inference Engine for Chest Radiographs.
    Strictly fail-closed: No inference or heatmaps without a verified trained checkpoint.
    """

    def __init__(self, weights_path: Optional[str] = None):
        if weights_path:
            self.weights_path = Path(weights_path)
        else:
            env_path = os.environ.get("CHEST_XRAY_WEIGHTS_PATH")
            if env_path and env_path.strip():
                self.weights_path = Path(env_path.strip())
            else:
                base_dir = Path(__file__).resolve().parent.parent.parent.parent
                self.weights_path = base_dir / "data" / "artifacts" / "dl1_densenet121_chest_xray.pth"

        self._model: Optional[Any] = None
        self._load_lock = threading.Lock()
        self._device: Optional[Any] = None
        self._torch: Optional[Any] = None
        self._transforms: Optional[Any] = None

    def _init_torch(self) -> None:
        if self._torch is None:
            import torch
            import torchvision.transforms as transforms
            self._torch = torch
            self._transforms = transforms
            self._device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    def is_available(self) -> bool:
        """
        Check if the model checkpoint exists, is valid, and can be loaded.
        Does not mutate system state or throw unhandled exceptions.
        """
        try:
            self._ensure_loaded()
            return self._model is not None
        except ChestXRayModelUnavailableError:
            return False
        except Exception as exc:
            logger.debug(f"[DL-001] Model availability check failed: {exc}")
            return False

    def get_readiness_status(self) -> Dict[str, Any]:
        """Returns readiness status for health check / runtime status reporting."""
        checkpoint_exists = self.weights_path.exists()
        file_size = self.weights_path.stat().st_size if checkpoint_exists else 0
        is_ready = self.is_available()
        return {
            "model_name": "DenseNet121-ChestXRay",
            "checkpoint_path": str(self.weights_path),
            "checkpoint_exists": checkpoint_exists,
            "checkpoint_size_bytes": file_size,
            "is_available": is_ready,
            "status": "READY" if is_ready else "CHECKPOINT_NOT_LOADED",
            "message": "Model loaded and ready" if is_ready else MODEL_UNAVAILABLE_MESSAGE,
        }

    def _ensure_loaded(self) -> Any:
        """
        Thread-safe lazy loader with strict validation.
        Raises ChestXRayModelUnavailableError if checkpoint cannot be loaded.
        """
        if self._model is not None:
            return self._model

        with self._load_lock:
            if self._model is not None:
                return self._model

            self._init_torch()
            self._model = validate_and_load_checkpoint(self.weights_path, self._device)
            return self._model

    def _load_and_validate_image(self, image_input: Any, image_id: Optional[str] = None) -> Image.Image:
        """
        Validates that the image input is a genuine existing image file or valid image bytes.
        STRICTLY PROHIBITS synthetic generation or fallback image creation.
        """
        log_id = image_id or "unknown"
        if not image_input or (isinstance(image_input, str) and not str(image_input).strip()):
            logger.error("[DL-001] Rejection (image_id=%s): Empty or null image input provided", log_id)
            raise InvalidImageInputError(INVALID_IMAGE_MESSAGE)

        if isinstance(image_input, (str, Path)):
            img_path = Path(image_input)
            if not img_path.exists():
                logger.error("[DL-001] Rejection (image_id=%s): Requested image does not exist", log_id)
                raise InvalidImageInputError("INVALID_IMAGE_INPUT: Requested image not found.")
            if not img_path.is_file():
                logger.error("[DL-001] Rejection (image_id=%s): Requested image is not a regular file", log_id)
                raise InvalidImageInputError("INVALID_IMAGE_INPUT: Requested image is not a regular file.")
            try:
                with open(img_path, "rb") as f:
                    data = f.read()
                if len(data) == 0:
                    raise InvalidImageInputError("Image file is empty (0 bytes).")
                img = Image.open(io.BytesIO(data))
                img.verify()
                # Reopen after verify()
                img = Image.open(io.BytesIO(data)).convert("RGB")
                return img
            except InvalidImageInputError:
                raise
            except Exception as exc:
                logger.error("[DL-001] Rejection (image_id=%s): Corrupt or unreadable image file (%s)", log_id, type(exc).__name__)
                raise InvalidImageInputError("INVALID_IMAGE_INPUT: Unable to read or decode image file.") from exc

        elif isinstance(image_input, bytes):
            if len(image_input) == 0:
                logger.error("[DL-001] Rejection (image_id=%s): Empty image payload", log_id)
                raise InvalidImageInputError("INVALID_IMAGE_INPUT: Image payload is empty.")
            try:
                img = Image.open(io.BytesIO(image_input))
                img.verify()
                img = Image.open(io.BytesIO(image_input)).convert("RGB")
                return img
            except Exception as exc:
                logger.error("[DL-001] Rejection (image_id=%s): Invalid image bytes (%s)", log_id, type(exc).__name__)
                raise InvalidImageInputError("INVALID_IMAGE_INPUT: Corrupt or invalid image data.") from exc

        else:
            raise InvalidImageInputError("INVALID_IMAGE_INPUT: Unsupported image input type.")

    def run_inference(
        self,
        image_path: Optional[str] = None,
        image_bytes: Optional[bytes] = None,
        save_overlay: bool = True,
        overlay_output_path: Optional[str] = None,
        image_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Executes clinical Chest X-Ray inference.
        Guarantees:
        - Fails closed with HTTP 503 if trained checkpoint is unavailable.
        - Fails closed with HTTP 400 if image input is missing, empty, or corrupt.
        - Never uses random weights or synthetic radiograph data.
        - Computes real Grad-CAM activations when requested.
        """
        # 1. Enforce model availability
        model = self._ensure_loaded()
        torch = self._torch
        transforms = self._transforms

        # 2. Enforce valid clinical image input
        target_input = image_bytes if image_bytes is not None else image_path
        pil_img = self._load_and_validate_image(target_input, image_id=image_id)

        # 3. Standard CheXNet / ImageNet preprocessing transform
        preprocess = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225],
            ),
        ])

        input_tensor = preprocess(pil_img).unsqueeze(0).to(self._device)

        # 4. Grad-CAM Hooks setup if overlay requested
        target_conv_layer = model.features.denseblock4.denselayer16.conv2
        activations: List[Any] = []
        gradients: List[Any] = []

        def forward_hook(module, inp, output):
            activations.append(output)

        def backward_hook(module, grad_in, grad_out):
            gradients.append(grad_out[0])

        fwd_handle = None
        bwd_handle = None

        try:
            if save_overlay:
                input_tensor.requires_grad = True
                fwd_handle = target_conv_layer.register_forward_hook(forward_hook)
                bwd_handle = target_conv_layer.register_full_backward_hook(backward_hook)

                logits = model(input_tensor)
                probs = torch.softmax(logits, dim=1).squeeze(0)

                pneumonia_score = logits[0, 1]
                model.zero_grad()
                pneumonia_score.backward(retain_graph=False)
            else:
                with torch.no_grad():
                    logits = model(input_tensor)
                    probs = torch.softmax(logits, dim=1).squeeze(0)

            prob_list = probs.detach().cpu().numpy().tolist()
            normal_prob = float(prob_list[0])
            pneumonia_prob = float(prob_list[1])

            predicted_idx = int(torch.argmax(probs).item())
            predicted_label = CHEST_XRAY_CLASSES[predicted_idx]
            confidence = float(prob_list[predicted_idx])

            # 5. Compute Grad-CAM Overlay if requested
            gradcam_b64 = None
            if save_overlay and activations and gradients:
                import numpy as np

                grad = gradients[0].detach().to(dtype=torch.float32).cpu().numpy()[0]   # [C, H, W]
                act = activations[0].detach().to(dtype=torch.float32).cpu().numpy()[0]    # [C, H, W]
                weights = np.mean(grad, axis=(1, 2))              # [C]

                cam = np.zeros(act.shape[1:], dtype=np.float32)
                for i, w in enumerate(weights):
                    cam += w * act[i]

                # Apply ReLU on heatmap activations and sanitize NaNs
                cam = np.nan_to_num(cam, nan=0.0, posinf=0.0, neginf=0.0)
                cam = np.maximum(cam, 0.0)
                cam_max = float(cam.max())
                if cam_max > 1e-8:
                    cam = cam / cam_max

                # Standard Jet Colormap conversion in pure NumPy
                r = np.clip(1.5 - np.abs(4.0 * cam - 3.0), 0.0, 1.0)
                g = np.clip(1.5 - np.abs(4.0 * cam - 2.0), 0.0, 1.0)
                b = np.clip(1.5 - np.abs(4.0 * cam - 1.0), 0.0, 1.0)
                rgb = (np.stack([r, g, b], axis=-1) * 255).astype(np.uint8)

                cam_pil = Image.fromarray(rgb).resize((224, 224), Image.Resampling.BILINEAR)
                orig_resized = pil_img.resize((224, 224)).convert("RGB")
                blended = Image.blend(orig_resized, cam_pil, alpha=0.45)

                if overlay_output_path:
                    target = Path(overlay_output_path)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    fd, tmp_name = tempfile.mkstemp(
                        prefix=".gradcam_",
                        suffix=".tmp.png",
                        dir=str(target.parent),
                    )
                    os.close(fd)
                    try:
                        blended.save(tmp_name, format="PNG")
                        os.replace(tmp_name, str(target))
                    except Exception:
                        try:
                            os.unlink(tmp_name)
                        except OSError as unlink_exc:
                            logger.debug("[DL-001] Failed to remove temp Grad-CAM file %s: %s", tmp_name, unlink_exc)
                        raise

                buf = io.BytesIO()
                blended.save(buf, format="PNG")
                gradcam_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")

        finally:
            if fwd_handle:
                fwd_handle.remove()
            if bwd_handle:
                bwd_handle.remove()

        return {
            "prediction": predicted_label,
            "confidence": round(confidence, 4),
            "probabilities": {
                "NORMAL": round(normal_prob, 4),
                "PNEUMONIA": round(pneumonia_prob, 4),
            },
            "findings": [
                {
                    "finding": "Pneumonia / Consolidation",
                    "probability": round(pneumonia_prob, 4),
                    "significance": "HIGH" if pneumonia_prob >= 0.50 else "LOW",
                },
                {
                    "finding": "Normal Lung Aeration",
                    "probability": round(normal_prob, 4),
                    "significance": "NORMAL" if normal_prob >= 0.50 else "REDUCED",
                },
            ],
            "overlay_path": overlay_output_path,
            "gradcam_base64": gradcam_b64,
            "model_version": "DenseNet121-v1.0-strict",
            "device": str(self._device),
            "synthetic_fallback": False,
            "predicted_label": predicted_label,
            "pneumonia_probability": round(pneumonia_prob, 4),
            "normal_probability": round(normal_prob, 4),
            "primary_activation_quadrant": "Consolidation / Focal Region" if pneumonia_prob >= 0.5 else "Clear Aeration",
            "heatmap_overlay_path": overlay_output_path,
        }


# Singleton engine instance
dl1_xray_engine = DL1ChestXRayEngine()


def analyze_chest_xray(
    image_path: Optional[str] = None,
    image_bytes: Optional[bytes] = None,
    save_overlay: bool = True,
    overlay_output_path: Optional[str] = None,
    image_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Entry point for chest X-ray clinical analysis.
    Raises:
        InvalidImageInputError: (HTTP 400) if image_path or bytes are missing or invalid.
        ChestXRayModelUnavailableError: (HTTP 503) if trained checkpoint is missing/invalid.
    """
    return dl1_xray_engine.run_inference(
        image_path=image_path,
        image_bytes=image_bytes,
        save_overlay=save_overlay,
        overlay_output_path=overlay_output_path,
        image_id=image_id,
    )


async def analyze_chest_xray_async(
    image_path: Optional[str] = None,
    image_bytes: Optional[bytes] = None,
    save_overlay: bool = True,
    overlay_output_path: Optional[str] = None,
    image_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Async wrapper for non-blocking analysis in FastAPI endpoints / background jobs."""
    import asyncio
    return await asyncio.to_thread(
        analyze_chest_xray,
        image_path=image_path,
        image_bytes=image_bytes,
        save_overlay=save_overlay,
        overlay_output_path=overlay_output_path,
        image_id=image_id,
    )
