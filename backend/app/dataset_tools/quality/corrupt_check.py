"""Corrupt and truncated image detection module.

Validates file existence, non-zero file size, standard image headers (JPEG,
PNG, WEBP), and tests full image decoding via Pillow.
"""

from pathlib import Path
from typing import Dict, Any, Tuple
from PIL import Image, ImageFile

# Prevent decompression bomb DOS attacks while allowing standard camera resolutions
Image.MAX_IMAGE_PIXELS = 100_000_000
# Allow PIL to catch and report truncated files rather than silently tolerating them
ImageFile.LOAD_TRUNCATED_IMAGES = False

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def check_single_image(file_path: Path) -> Tuple[bool, str, Dict[str, Any]]:
    """Inspect one image file for physical integrity.

    Returns:
        (is_valid: bool, reason: str, metadata: dict)
    """
    file_path = Path(file_path)
    if not file_path.exists():
        return False, "File does not exist", {}

    size_bytes = file_path.stat().st_size
    if size_bytes == 0:
        return False, "Empty file (0 bytes)", {"file_size": 0}

    if size_bytes < 100:
        return False, "File too small to be a valid image (<100 bytes)", {"file_size": size_bytes}

    ext = file_path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        return False, f"Unsupported extension: {ext}", {"file_size": size_bytes}

    # Verify header and structure
    try:
        with Image.open(file_path) as img:
            img_format = img.format
            width, height = img.size
            mode = img.mode

            # verify() checks stream headers without decoding full pixel data
            img.verify()

        # Re-open to verify full pixel stream decoding
        with Image.open(file_path) as img:
            img.load()

        meta = {
            "format": img_format,
            "width": width,
            "height": height,
            "mode": mode,
            "file_size_bytes": size_bytes,
        }
        return True, "Valid image", meta

    except Exception as exc:
        return False, f"Corrupt image stream: {type(exc).__name__} ({str(exc)})", {"file_size_bytes": size_bytes}
