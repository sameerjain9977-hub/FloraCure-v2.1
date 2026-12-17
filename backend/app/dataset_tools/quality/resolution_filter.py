"""Resolution and aspect ratio screening module."""

from pathlib import Path
from typing import Tuple, Dict, Any
from PIL import Image

# Minimum recommended dimensions for MobileNetV3 / ResNet botanical classification
MIN_WIDTH = 224
MIN_HEIGHT = 224
MAX_ASPECT_RATIO = 3.0  # Reject extreme panoramas or distorted slivers
MIN_ASPECT_RATIO = 0.33


def check_resolution(
    file_path: Path, min_w: int = MIN_WIDTH, min_h: int = MIN_HEIGHT
) -> Tuple[bool, str, Dict[str, Any]]:
    """Verify that an image meets minimum resolution and aspect ratio constraints."""
    try:
        with Image.open(file_path) as img:
            w, h = img.size
            aspect = w / h if h > 0 else 0

        info = {"width": w, "height": h, "aspect_ratio": round(aspect, 3)}

        if w < min_w or h < min_h:
            return False, f"Resolution too low: {w}x{h} (minimum {min_w}x{min_h})", info

        if aspect > MAX_ASPECT_RATIO or aspect < MIN_ASPECT_RATIO:
            return False, f"Extreme aspect ratio ({aspect:.2f})", info

        return True, "Resolution passed", info
    except Exception as exc:
        return False, f"Failed reading dimensions: {exc}", {}
