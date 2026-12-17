"""Duplicate detection module: exact MD5/SHA256 and perceptual difference hash (dHash).

Detects identical file copies (exact duplicates) as well as re-compressed,
resized, or cross-source mirrored plant photographs (near-duplicates).
"""

import hashlib
from pathlib import Path
from typing import Dict, List, Tuple, Any
from PIL import Image
import numpy as np


def compute_hashes(file_path: Path, hash_size: int = 8) -> Tuple[str, str, str]:
    """Compute MD5, SHA256, and perceptual dHash for a given image file.

    Returns:
        (md5_hex, sha256_hex, dhash_hex)
    """
    file_path = Path(file_path)

    # 1. Exact byte hashes
    md5 = hashlib.md5()
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            md5.update(chunk)
            sha256.update(chunk)

    md5_hex = md5.hexdigest()
    sha256_hex = sha256.hexdigest()

    # 2. Perceptual Difference Hash (dHash)
    # Grayscale -> Resize to (hash_size + 1, hash_size) -> Compare adjacent pixels
    try:
        with Image.open(file_path) as img:
            gray = img.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
            pixels = np.array(gray)
            # Difference between adjacent columns
            diff = pixels[:, 1:] > pixels[:, :-1]
            # Convert boolean array to hex string
            dhash_int = 0
            for bit in diff.flatten():
                dhash_int = (dhash_int << 1) | int(bit)
            dhash_hex = f"{dhash_int:0{hash_size * hash_size // 4}x}"
    except Exception:
        dhash_hex = ""

    return md5_hex, sha256_hex, dhash_hex


def hamming_distance(hash1_hex: str, hash2_hex: str) -> int:
    """Compute Hamming distance between two hex hashes of equal bit length."""
    if not hash1_hex or not hash2_hex or len(hash1_hex) != len(hash2_hex):
        return 999
    try:
        x = int(hash1_hex, 16) ^ int(hash2_hex, 16)
        return bin(x).count("1")
    except ValueError:
        return 999


def find_duplicates(
    image_paths: List[Path], max_hamming_distance: int = 4
) -> Tuple[Dict[str, List[Path]], List[Dict[str, Any]]]:
    """Scan list of images and return exact duplicates and near-duplicate pairs.

    Returns:
        exact_dupes: {md5: [file1, file2, ...]}
        near_dupes: [{'file1': path, 'file2': path, 'distance': d}]
    """
    records = []
    for p in image_paths:
        try:
            m5, sha, dh = compute_hashes(p)
            records.append({"path": p, "md5": m5, "dhash": dh})
        except Exception:
            continue

    # Exact duplicates by MD5
    md5_map: Dict[str, List[Path]] = {}
    for r in records:
        md5_map.setdefault(r["md5"], []).append(r["path"])
    exact_dupes = {k: v for k, v in md5_map.items() if len(v) > 1}

    # Near duplicates by dHash
    near_dupes = []
    n = len(records)
    for i in range(n):
        for j in range(i + 1, n):
            h1 = records[i]["dhash"]
            h2 = records[j]["dhash"]
            if h1 and h2:
                dist = hamming_distance(h1, h2)
                if dist <= max_hamming_distance:
                    near_dupes.append({
                        "file1": str(records[i]["path"]),
                        "file2": str(records[j]["path"]),
                        "distance": dist,
                        "exact_match": records[i]["md5"] == records[j]["md5"],
                    })

    return exact_dupes, near_dupes
