"""Independent Plant Disease Classification inference service for FloraCure v2.1."""

from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Any, Optional

import torch
import torch.nn as nn
from PIL import Image, ImageOps
from torchvision import transforms
from torchvision.models import mobilenet_v3_small

from backend.app.core.config import settings
from backend.app.data.disease_labels import DISEASE_CLASSES_BY_KEY

logger = logging.getLogger("floracure.disease_ml")


class DiseaseInferenceError(RuntimeError):
    """Raised when the disease classification model cannot load or run inference."""


def _resolve_checkpoint_path(configured_path: str) -> Path:
    raw = Path(configured_path)
    if raw.is_file():
        return raw.resolve()

    project_root = Path(__file__).resolve().parents[3]
    rel = (project_root / configured_path).resolve()
    if rel.is_file():
        return rel

    raise DiseaseInferenceError(
        f"Plant disease classification checkpoint not found at '{configured_path}'. "
        "Train the disease model or configure MODEL_DISEASE_CHECKPOINT_PATH."
    )


def _select_device(requested_device: str) -> torch.device:
    req = (requested_device or "auto").strip().lower()
    if req == "cpu":
        return torch.device("cpu")
    if req == "cuda":
        if torch.cuda.is_available():
            return torch.device("cuda")
        raise DiseaseInferenceError("CUDA requested for disease inference, but unavailable.")
    if req == "mps":
        if torch.backends.mps.is_available():
            return torch.device("mps")
        raise DiseaseInferenceError("MPS requested for disease inference, but unavailable.")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


class DiseaseClassifier:
    """Thread-safe MobileNetV3-Small plant disease & health classifier."""

    def __init__(self, checkpoint_path: str, device_pref: str = "auto") -> None:
        self.checkpoint_path = _resolve_checkpoint_path(checkpoint_path)
        self.device = _select_device(device_pref)

        try:
            ckpt = torch.load(self.checkpoint_path, map_location="cpu", weights_only=True)
        except Exception as exc:
            raise DiseaseInferenceError(
                f"Failed to load disease checkpoint '{self.checkpoint_path}': {exc}"
            ) from exc

        class_names: list[str] = list(ckpt.get("class_names") or [])
        num_classes = int(ckpt.get("num_classes") or len(class_names))
        if num_classes <= 0 or len(class_names) != num_classes:
            raise DiseaseInferenceError("Invalid disease checkpoint metadata: missing class_names.")

        self.class_names = class_names
        self.class_metadata = ckpt.get("class_metadata") or []
        self.input_size = int(ckpt.get("input_size") or 224)
        self.padding_rgb = tuple(ckpt.get("padding_rgb") or (124, 116, 104))

        model = mobilenet_v3_small(weights=None)
        in_features = model.classifier[-1].in_features
        model.classifier[-1] = nn.Linear(in_features, num_classes)
        try:
            model.load_state_dict(ckpt["model_state_dict"])
        except Exception as exc:
            raise DiseaseInferenceError(f"Disease model weights mismatch: {exc}") from exc

        model.to(self.device)
        model.eval()
        self.model = model
        self._inference_lock = threading.Lock()
        self._normalize = transforms.Compose(
            [
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
            ]
        )
        logger.info(
            "Loaded MobileNetV3-Small plant disease classifier (%d classes) on %s",
            num_classes,
            self.device,
        )

    def preprocess(self, image: Image.Image) -> torch.Tensor:
        if image.mode != "RGB":
            image = image.convert("RGB")
        letterboxed = ImageOps.pad(
            image,
            (self.input_size, self.input_size),
            method=Image.Resampling.BILINEAR,
            color=self.padding_rgb,
            centering=(0.5, 0.5),
        )
        return self._normalize(letterboxed).unsqueeze(0)

    def predict_image(self, image: Image.Image, top_k: int = 3) -> list[dict[str, Any]]:
        try:
            tensor = self.preprocess(image).to(self.device)
            with self._inference_lock:
                with torch.no_grad():
                    logits = self.model(tensor)
                    probs = torch.softmax(logits, dim=1).squeeze(0).cpu()
        except Exception as exc:
            raise DiseaseInferenceError(f"Disease classification inference failed: {exc}") from exc

        k = max(1, min(top_k, len(self.class_names)))
        top_probs, top_indices = torch.topk(probs, k=k)

        meta_by_key = {item["key"]: item for item in self.class_metadata if isinstance(item, dict) and "key" in item}

        results: list[dict[str, Any]] = []
        for prob_t, idx_t in zip(top_probs, top_indices):
            idx = int(idx_t.item())
            key = self.class_names[idx]
            meta = meta_by_key.get(key) or DISEASE_CLASSES_BY_KEY.get(key, {})
            results.append(
                {
                    "class_id": idx,
                    "disease_key": key,
                    "display_name": meta.get("display_name", key.replace("_", " ")),
                    "confidence": round(float(prob_t.item()), 4),
                    "is_healthy": bool(meta.get("is_healthy", False)),
                    "severity_level": meta.get("severity_level", "unknown"),
                    "guidance_topic_id": meta.get("guidance_topic_id"),
                    "summary": meta.get("summary"),
                }
            )
        return results


_classifier_lock = threading.Lock()
_classifier_instance: Optional[DiseaseClassifier] = None


def get_disease_classifier() -> DiseaseClassifier:
    global _classifier_instance
    with _classifier_lock:
        if _classifier_instance is None:
            _classifier_instance = DiseaseClassifier(
                checkpoint_path=settings.MODEL_DISEASE_CHECKPOINT_PATH,
                device_pref=settings.MODEL_DEVICE,
            )
        return _classifier_instance


def reset_disease_classifier() -> None:
    global _classifier_instance
    with _classifier_lock:
        _classifier_instance = None
