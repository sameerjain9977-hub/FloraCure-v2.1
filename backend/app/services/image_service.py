"""FloraCure – Secure Image Upload and Thumbnail Generation Service
Implements byte-level image validation, format verification, size limits,
decompression bomb prevention, and thumbnail generation.
"""

from io import BytesIO
import os
from pathlib import Path
from typing import Optional, Tuple
import uuid
import warnings
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB
SUPPORTED_FORMATS = {"JPEG", "PNG", "WEBP"}
FORMAT_EXTENSIONS = {
    "JPEG": "jpg",
    "PNG": "png",
    "WEBP": "webp",
}
THUMBNAIL_MAX_SIZE = (300, 300)

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
UPLOADS_DIR = _PROJECT_ROOT / "uploads"
SCANS_DIR = UPLOADS_DIR / "scans"
THUMBNAILS_DIR = UPLOADS_DIR / "thumbnails"
SUBMISSIONS_DIR = UPLOADS_DIR / "submissions"
GARDEN_DIR = UPLOADS_DIR / "garden"

# Ensure directories exist
SCANS_DIR.mkdir(parents=True, exist_ok=True)
THUMBNAILS_DIR.mkdir(parents=True, exist_ok=True)
SUBMISSIONS_DIR.mkdir(parents=True, exist_ok=True)
GARDEN_DIR.mkdir(parents=True, exist_ok=True)


class ImageValidationError(ValueError):
    """Raised when an uploaded file fails security or format validation."""


def validate_image_bytes(content: bytes) -> Tuple[Image.Image, str]:
    """
    Validate raw byte stream of an image.
    Verifies:
      1. Non-empty
      2. Max size <= 5 MB
      3. Valid decodable raster data
      4. Format in (JPEG, PNG, WEBP)
      5. Protection against decompression bomb attacks
    Returns a loaded PIL.Image instance and normalized format string.
    """
    if not content:
        raise ImageValidationError("The uploaded image file is empty.")

    if len(content) > MAX_FILE_SIZE_BYTES:
        size_mb = len(content) / (1024 * 1024)
        raise ImageValidationError(
            f"File size exceeds maximum allowed 5 MB limit (received {size_mb:.2f} MB)."
        )

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            # First pass: open and check format
            with Image.open(BytesIO(content)) as img:
                fmt = img.format
                if fmt not in SUPPORTED_FORMATS:
                    raise ImageValidationError(
                        f"Unsupported image format: {fmt}. Only JPG, PNG, and WEBP are accepted."
                    )
                # Second pass: fully load pixel data to catch truncated or corrupted files
                img.load()
                # Copy image so it survives closing BytesIO
                loaded_img = img.copy()

    except ImageValidationError:
        raise
    except Image.DecompressionBombError as e:
        raise ImageValidationError("Image rejected: potential decompression bomb attack detected.") from e
    except Image.DecompressionBombWarning as w:
        raise ImageValidationError("Image rejected: image dimensions exceed safe limits.") from w
    except (UnidentifiedImageError, OSError, ValueError) as err:
        raise ImageValidationError("The uploaded file is corrupt or not a valid image.") from err

    return loaded_img, fmt


def save_image_and_thumbnail(
    image: Image.Image,
    fmt: str,
    category: str = "scans",
) -> Tuple[str, str, Path]:
    """
    Save sanitized image and generate a thumbnail.
    Uses UUID-based filenames to prevent directory traversal or overwrites.
    Returns:
      (image_url, thumbnail_url, full_image_path)
    """
    ext = FORMAT_EXTENSIONS.get(fmt, "jpg")
    file_uuid = uuid.uuid4().hex
    filename = f"{file_uuid}.{ext}"

    if category == "submissions":
        target_dir = SUBMISSIONS_DIR
        url_prefix = "/uploads/submissions"
    elif category == "garden":
        target_dir = GARDEN_DIR
        url_prefix = "/uploads/garden"
    else:
        target_dir = SCANS_DIR
        url_prefix = "/uploads/scans"

    image_path = target_dir / filename
    thumb_path = THUMBNAILS_DIR / f"{file_uuid}_thumb.{ext}"

    # Normalize color mode: convert RGBA to RGB if saving as JPEG
    save_img = image
    if fmt == "JPEG" and save_img.mode in ("RGBA", "P"):
        save_img = save_img.convert("RGB")

    # Save original image (stripped of any active scripts/EXIF)
    save_img.save(image_path, format=fmt, quality=92, optimize=True)

    # Generate and save aspect-preserving thumbnail
    thumb_img = save_img.copy()
    thumb_img.thumbnail(THUMBNAIL_MAX_SIZE, Image.Resampling.LANCZOS)
    thumb_img.save(thumb_path, format=fmt, quality=85, optimize=True)

    image_url = f"{url_prefix}/{filename}"
    thumbnail_url = f"/uploads/thumbnails/{file_uuid}_thumb.{ext}"

    return image_url, thumbnail_url, image_path
