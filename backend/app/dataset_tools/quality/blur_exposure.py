"""Blur and exposure screening module.

Implements Laplacian variance blur detection and exposure (over/under)
screening using standard Pillow and NumPy without requiring OpenCV.
"""

from pathlib import Path
from typing import Tuple, Dict, Any
from PIL import Image
import numpy as np


def compute_laplacian_variance(gray_array: np.ndarray) -> float:
    """Calculate variance of the 2D Laplacian operator as a focus/blur metric.

    Higher values indicate sharp edges (in-focus); lower values indicate blur.
    """
    # 3x3 discrete Laplacian kernel
    # [ 0,  1,  0 ]
    # [ 1, -4,  1 ]
    # [ 0,  1,  0 ]
    padded = np.pad(gray_array, pad_width=1, mode="edge").astype(np.float32)
    lap = (
        padded[:-2, 1:-1]
        + padded[2:, 1:-1]
        + padded[1:-1, :-2]
        + padded[1:-1, 2:]
        - 4 * padded[1:-1, 1:-1]
    )
    return float(np.var(lap))


def analyze_exposure_and_blur(
    file_path: Path,
    blur_threshold: float = 100.0,
    dark_threshold: float = 30.0,
    bright_threshold: float = 230.0,
) -> Tuple[bool, str, Dict[str, Any]]:
    """Analyze image sharpness and exposure distribution.

    Returns:
        (passed: bool, reason: str, metrics: dict)
    """
    try:
        with Image.open(file_path) as img:
            # Resize large images for fast quality estimation
            img_small = img.convert("L").resize((512, 512), Image.Resampling.BILINEAR)
            pixels = np.array(img_small, dtype=np.float32)

        lap_var = compute_laplacian_variance(pixels)
        mean_lum = float(np.mean(pixels))
        std_lum = float(np.std(pixels))

        # Percentage of pixels in extreme zones (crushed shadows / blown highlights)
        pct_underexposed = float(np.mean(pixels < dark_threshold) * 100)
        pct_overexposed = float(np.mean(pixels > bright_threshold) * 100)

        metrics = {
            "blur_score": round(lap_var, 2),
            "mean_luminance": round(mean_lum, 2),
            "contrast_std": round(std_lum, 2),
            "pct_underexposed": round(pct_underexposed, 1),
            "pct_overexposed": round(pct_overexposed, 1),
        }

        reasons = []
        if lap_var < blur_threshold:
            reasons.append(f"Blurry (score {lap_var:.1f} < {blur_threshold})")
        if pct_underexposed > 60.0:
            reasons.append(f"Severely underexposed ({pct_underexposed:.1f}% shadows)")
        if pct_overexposed > 60.0:
            reasons.append(f"Severely overexposed ({pct_overexposed:.1f}% highlights)")
        if std_lum < 15.0:
            reasons.append(f"Very low contrast (std {std_lum:.1f})")

        if reasons:
            return False, "; ".join(reasons), metrics

        return True, "Sharpness and exposure acceptable", metrics

    except Exception as exc:
        return False, f"Failed image analysis: {exc}", {}
