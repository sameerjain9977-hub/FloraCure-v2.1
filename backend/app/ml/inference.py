"""FloraCure – MobileNetV3-Small Inference Engine
Loads the preserved trained 40-class checkpoint and performs deterministic
aspect-preserving letterbox inference.
"""

from __future__ import annotations
from io import BytesIO
import json
import logging
import os
from pathlib import Path
import threading
import warnings
from typing import Dict, List, Optional, Tuple, Any

import torch
from PIL import Image, ImageOps, UnidentifiedImageError
from torchvision import transforms
from torchvision.models import mobilenet_v3_small

from backend.app.core.config import settings
from backend.app.data.dimpsar_labels import DIMPSAR_LABELS

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG_PATH = _PROJECT_ROOT / "backend/app/ml/training_config.json"


def _resolve_checkpoint_path() -> Path:
    configured = (os.getenv("MODEL_CHECKPOINT_PATH") or settings.MODEL_CHECKPOINT_PATH or "").strip()
    if not configured:
        return _PROJECT_ROOT / "backend/app/ml/checkpoints/best_model.pt"
    candidate = Path(configured)
    return candidate if candidate.is_absolute() else (_PROJECT_ROOT / candidate)


DEFAULT_CHECKPOINT_PATH = _resolve_checkpoint_path()
SUPPORTED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}


class PlantInferenceError(RuntimeError):
    """Raised when inference cannot be completed."""


class PlantClassifier:
    """Thread-safe singleton inference engine for FloraCure's MobileNetV3-Small model."""

    _instance: Optional["PlantClassifier"] = None
    _singleton_lock = threading.Lock()

    def __init__(
        self,
        config_path: Path = DEFAULT_CONFIG_PATH,
        checkpoint_path: Path = DEFAULT_CHECKPOINT_PATH,
    ) -> None:
        self.config_path = Path(config_path)
        self.checkpoint_path = Path(checkpoint_path)

        with self.config_path.open(encoding="utf-8") as stream:
            self.config = json.load(stream)

        if self.config.get("model") != "mobilenet_v3_small":
            raise ValueError("Inference config must select mobilenet_v3_small")
        if int(self.config.get("input_size", 0)) != 224:
            raise ValueError("FloraCure MobileNetV3-Small inference requires 224x224 input")

        self.class_indices = sorted(DIMPSAR_LABELS)
        if self.class_indices != list(range(40)):
            raise ValueError("DIMPSAR label mapping must contain class indices 0–39")
        self.class_names = [DIMPSAR_LABELS[i]["common_name"] for i in self.class_indices]

        self.device: Optional[torch.device] = None
        self.model: Optional[torch.nn.Module] = None
        self._inference_lock = threading.Lock()
        self._transform = self._build_transform()
        self._loaded = False

    def _build_transform(self):
        """Construct aspect-preserving letterbox transform matching model training."""
        size = int(self.config["input_size"])
        padding = tuple(int(v) for v in self.config["padding_color_rgb"])
        normalization = self.config["normalization"]

        def letterbox(image: Image.Image) -> Image.Image:
            if image.mode != "RGB":
                image = image.convert("RGB")
            return ImageOps.pad(
                image,
                (size, size),
                method=Image.Resampling.BILINEAR,
                color=padding,
                centering=(0.5, 0.5),
            )

        return transforms.Compose([
            letterbox,
            transforms.ToTensor(),
            transforms.Normalize(mean=normalization["mean"], std=normalization["std"]),
        ])

    def load(self) -> None:
        """Load and validate the fixed checkpoint; safe to call multiple times."""
        if self._loaded and self.model is not None:
            return

        with self._inference_lock:
            if self._loaded and self.model is not None:
                return

            checkpoint_path = _resolve_checkpoint_path() if self.checkpoint_path == DEFAULT_CHECKPOINT_PATH else self.checkpoint_path
            if not checkpoint_path.is_file():
                raise PlantInferenceError(
                    "Plant identification weights are not configured on this server yet. "
                    "Mount the trained checkpoint at MODEL_CHECKPOINT_PATH to enable image scans."
                )

            checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
            if checkpoint.get("model") != "mobilenet_v3_small":
                raise ValueError("Checkpoint is not a MobileNetV3-Small model")

            state = checkpoint.get("model_state_dict")
            if not isinstance(state, dict):
                raise ValueError("Checkpoint has no valid model_state_dict")

            model = mobilenet_v3_small(weights=None)
            final_layer = model.classifier[-1]
            if not isinstance(final_layer, torch.nn.Linear):
                raise TypeError("Unexpected MobileNetV3-Small classifier layout")
            model.classifier[-1] = torch.nn.Linear(final_layer.in_features, len(self.class_indices))
            model.load_state_dict(state, strict=True)

            requested_device = (os.getenv("MODEL_DEVICE") or settings.MODEL_DEVICE or "auto").strip().lower()
            if requested_device in {"cpu", "cuda", "mps"}:
                device = torch.device(requested_device)
            else:
                device = torch.device(
                    "mps" if torch.backends.mps.is_available() else "cpu"
                )
            model.to(device)
            model.eval()

            self.model = model
            self.device = device
            self._loaded = True
            logger.info("FloraCure MobileNetV3-Small model successfully loaded on %s", device)

    def predict_image(
        self,
        image: Image.Image,
        top_k: int = 3,
    ) -> List[Dict[str, Any]]:
        """
        Run inference on a PIL.Image and return ranked predictions with confidence scores.
        """
        if not self._loaded or self.model is None or self.device is None:
            self.load()

        if image.mode != "RGB":
            image = image.convert("RGB")

        tensor = self._transform(image).unsqueeze(0).to(self.device)

        try:
            with self._inference_lock, torch.inference_mode():
                logits = self.model(tensor)
                probabilities = torch.softmax(logits[0], dim=0)
                values, indices = torch.topk(probabilities, k=min(top_k, len(self.class_indices)))
                values = values.detach().cpu().tolist()
                indices = indices.detach().cpu().tolist()
        except Exception as exc:
            logger.exception("Plant identification inference failed: %s", exc)
            raise PlantInferenceError(f"Inference execution failed: {str(exc)}") from exc

        return [
            {
                "class_id": int(index),
                "herb_name": self.class_names[index],
                "confidence": round(float(score), 4),
            }
            for index, score in zip(indices, values)
        ]


_classifier_instance: Optional[PlantClassifier] = None
_instance_lock = threading.Lock()


def get_plant_classifier() -> PlantClassifier:
    """Return the application-wide singleton PlantClassifier instance."""
    global _classifier_instance
    if _classifier_instance is None:
        with _instance_lock:
            if _classifier_instance is None:
                instance = PlantClassifier()
                instance.load()
                _classifier_instance = instance
    return _classifier_instance


def reset_plant_classifier() -> None:
    """Clear cached PlantClassifier singleton so a promoted or rolled-back checkpoint reloads."""
    global _classifier_instance
    with _instance_lock:
        _classifier_instance = None
