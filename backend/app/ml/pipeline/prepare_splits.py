"""Reproducible 60-class train/val/test split preparation with leakage prevention.

Features:
- Strict license-tier isolation: ``commercial`` (default), ``non_commercial``, or
  explicit ``research_all`` (never silently mixes commercial/non-commercial).
- Source-group-aware splitting so multiple photographs from the same GBIF/iNat
  source record always stay in the same split.
- Exact MD5 deduplication and perceptual dHash near-duplicate screening.
- Zero-leakage assertions across splits (paths, MD5 hashes, source_group_id).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[4]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.dataset_tools.quality.deduplication import compute_hashes, hamming_distance

CANONICAL_HERBS_PATH = PROJECT_ROOT / "backend/app/data/canonical_herbs_data.json"
METADATA_DIR = PROJECT_ROOT / "datasets/metadata"

MANIFEST_BY_TIER = {
    "commercial": METADATA_DIR / "manifest_commercial.csv",
    "non_commercial": METADATA_DIR / "manifest_non_commercial.csv",
    "research_all": METADATA_DIR / "image_manifest.csv",
}

SPLIT_FIELDS = [
    "row_index",
    "class_index",
    "class_name",
    "scientific_name",
    "source_dataset",
    "source_record_id",
    "source_group_id",
    "original_url",
    "image_path",
    "exact_license",
    "license_url",
    "license_category",
    "commercial_use_allowed",
    "attribution_creator",
    "md5",
    "dhash",
    "width",
    "height",
    "file_size_bytes",
    "split",
]

ACCEPTED_STATUSES = {"approved", "pilot_approved"}
DEFAULT_RATIOS = {"train": 0.70, "val": 0.15, "test": 0.15}
MAX_IMAGE_PIXELS = 40_000_000


def _load_canonical_classes() -> list[dict[str, Any]]:
    data = json.loads(CANONICAL_HERBS_PATH.read_text(encoding="utf-8"))
    if len(data) != 60:
        raise ValueError(f"Expected 60 canonical herbs in {CANONICAL_HERBS_PATH}, found {len(data)}")
    return data


def _source_group_key(row: dict[str, str], rel_path: str) -> str:
    src = (row.get("source_dataset") or "unknown").strip()
    rec = (row.get("source_record_id") or "").strip()
    if rec:
        return f"{src}:{rec}"
    url = (row.get("original_url") or "").strip()
    if url:
        return f"{src}:{url}"
    return f"{src}:{rel_path}"


def _allocate_class_groups(
    groups: list[list[dict[str, Any]]],
    rng: random.Random,
    ratios: dict[str, float] = DEFAULT_RATIOS,
) -> dict[str, list[dict[str, Any]]]:
    """Assign source groups within one class to train/val/test without splitting groups."""
    shuffled = list(groups)
    rng.shuffle(shuffled)
    # Sort largest groups first only after shuffle tie-break for balanced counts
    total = sum(len(g) for g in shuffled)
    targets = {
        "train": total * ratios["train"],
        "val": total * ratios["val"],
        "test": total * ratios["test"],
    }
    assigned: dict[str, list[dict[str, Any]]] = {"train": [], "val": [], "test": []}
    counts = {"train": 0, "val": 0, "test": 0}

    # Ensure val and test each receive at least 1 group when >= 3 groups exist
    if len(shuffled) >= 3:
        for split_name in ("train", "val", "test"):
            grp = shuffled.pop(0)
            assigned[split_name].extend(grp)
            counts[split_name] += len(grp)

    for grp in shuffled:
        # Pick split with greatest remaining deficit relative to target
        best_split = max(
            ("train", "val", "test"),
            key=lambda s: (targets[s] - counts[s], s == "train"),
        )
        assigned[best_split].extend(grp)
        counts[best_split] += len(grp)

    return assigned


def prepare_splits(
    license_tier: str = "commercial",
    output_dir: Path | None = None,
    seed: int = 42,
    dhash_threshold: int = 4,
    max_per_class: int | None = None,
    verify_images: bool = True,
) -> dict[str, Any]:
    """Build reproducible, source-group-aware train/val/test split manifests."""
    if license_tier not in MANIFEST_BY_TIER:
        raise ValueError(f"Unsupported license_tier={license_tier!r}. Choose from {list(MANIFEST_BY_TIER)}")

    manifest_path = MANIFEST_BY_TIER[license_tier]
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}. Run license_partition first.")

    if output_dir is None:
        output_dir = METADATA_DIR / f"splits_{license_tier}"
    output_dir.mkdir(parents=True, exist_ok=True)

    canonical = _load_canonical_classes()
    with manifest_path.open("r", newline="", encoding="utf-8") as fh:
        manifest_rows = list(csv.DictReader(fh))

    rng = random.Random(seed)
    seen_paths: set[str] = set()
    seen_md5: dict[str, str] = {}
    seen_dhashes: list[tuple[str, str]] = []  # (dhash, path)
    excluded: list[dict[str, str]] = []
    samples_by_class: dict[int, list[dict[str, Any]]] = defaultdict(list)

    for row in manifest_rows:
        if row.get("verification_status") not in ACCEPTED_STATUSES:
            excluded.append({"path": row.get("local_path", ""), "reason": "unapproved_status"})
            continue

        rel_str = (row.get("local_path") or "").strip()
        rel_path = Path(rel_str)
        if rel_path.is_absolute() or ".." in rel_path.parts or rel_path.parts[:2] != ("datasets", "selected"):
            excluded.append({"path": rel_str, "reason": "outside_datasets_selected"})
            continue

        if rel_str in seen_paths:
            excluded.append({"path": rel_str, "reason": "duplicate_manifest_path"})
            continue
        seen_paths.add(rel_str)

        abs_path = (PROJECT_ROOT / rel_path).resolve()
        if not abs_path.is_file():
            excluded.append({"path": rel_str, "reason": "missing_file"})
            continue

        class_idx = int(row["species_id"])
        class_name = row["common_name"]
        if not (0 <= class_idx < 60) or canonical[class_idx]["common_name"] != class_name:
            raise ValueError(f"Canonical class mismatch at {rel_str}: ({class_idx}, {class_name})")

        if verify_images:
            try:
                with Image.open(abs_path) as img:
                    if img.width * img.height > MAX_IMAGE_PIXELS:
                        excluded.append({"path": rel_str,
                                         "reason": f"oversized_image:{img.width}x{img.height}>{MAX_IMAGE_PIXELS}_pixels"})
                        continue
                    img.load()
                    width, height = img.size
                md5, _sha256, dhash = compute_hashes(abs_path)
            except Exception as exc:
                excluded.append({"path": rel_str, "reason": f"corrupt_image: {exc}"})
                continue
        else:
            width = int(row.get("width") or 0)
            height = int(row.get("height") or 0)
            md5 = (row.get("md5_hash") or hashlib.md5(abs_path.read_bytes()).hexdigest()).lower()
            dhash = (row.get("dhash") or "").strip()

        if md5 in seen_md5:
            excluded.append({"path": rel_str, "reason": f"exact_md5_duplicate_of:{seen_md5[md5]}"})
            continue

        near_dup_match = None
        if dhash and dhash_threshold >= 0:
            for prev_dhash, prev_path in seen_dhashes:
                if prev_dhash and hamming_distance(dhash, prev_dhash) <= dhash_threshold:
                    near_dup_match = prev_path
                    break
        if near_dup_match:
            excluded.append({"path": rel_str, "reason": f"near_dhash_duplicate_of:{near_dup_match}"})
            continue

        seen_md5[md5] = rel_str
        if dhash:
            seen_dhashes.append((dhash, rel_str))

        samples_by_class[class_idx].append(
            {
                "class_index": class_idx,
                "class_name": class_name,
                "scientific_name": row.get("accepted_scientific_name") or canonical[class_idx]["scientific_name"],
                "source_dataset": row.get("source_dataset", ""),
                "source_record_id": row.get("source_record_id", ""),
                "source_group_id": _source_group_key(row, rel_str),
                "original_url": row.get("original_url", ""),
                "image_path": rel_str,
                "exact_license": row.get("exact_license", ""),
                "license_url": row.get("license_url", ""),
                "license_category": row.get("license_category", ""),
                "commercial_use_allowed": row.get("commercial_use_allowed", ""),
                "attribution_creator": row.get("attribution_creator", ""),
                "md5": md5,
                "dhash": dhash,
                "width": width,
                "height": height,
                "file_size_bytes": abs_path.stat().st_size,
            }
        )

    split_rows: list[dict[str, Any]] = []
    per_class_counts: dict[str, dict[str, int]] = {}

    for class_idx in sorted(samples_by_class.keys()):
        items = samples_by_class[class_idx]
        if max_per_class is not None and len(items) > max_per_class:
            rng.shuffle(items)
            items = items[:max_per_class]

        groups_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for item in items:
            groups_map[item["source_group_id"]].append(item)

        allocated = _allocate_class_groups(list(groups_map.values()), rng)
        c_name = canonical[class_idx]["common_name"]
        per_class_counts[c_name] = {s: len(allocated[s]) for s in ("train", "val", "test")}

        for split_name in ("train", "val", "test"):
            for item in allocated[split_name]:
                row_copy = dict(item)
                row_copy["split"] = split_name
                split_rows.append(row_copy)

    # Sort deterministically and assign row_index
    split_rows.sort(key=lambda r: (r["class_index"], r["split"], r["image_path"]))
    for idx, r in enumerate(split_rows):
        r["row_index"] = idx

    # Leakage verification across splits
    sets_by_split: dict[str, dict[str, set[str]]] = {
        s: {"md5": set(), "path": set(), "group": set()} for s in ("train", "val", "test")
    }
    for r in split_rows:
        s = r["split"]
        sets_by_split[s]["md5"].add(r["md5"])
        sets_by_split[s]["path"].add(r["image_path"])
        sets_by_split[s]["group"].add(r["source_group_id"])

    for a, b in (("train", "val"), ("train", "test"), ("val", "test")):
        for key in ("md5", "path", "group"):
            overlap = sets_by_split[a][key] & sets_by_split[b][key]
            if overlap:
                raise RuntimeError(f"Leakage detected between {a} and {b} on {key}: {len(overlap)} items")

    split_csv = output_dir / "split_manifest.csv"
    with split_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=SPLIT_FIELDS)
        writer.writeheader()
        writer.writerows(split_rows)

    class_map_path = output_dir / "class_mapping.json"
    class_map_path.write_text(
        json.dumps([{"class_index": i, "common_name": h["common_name"], "scientific_name": h["scientific_name"]} for i, h in enumerate(canonical)], indent=2)
        + "\n",
        encoding="utf-8",
    )

    split_counts = Counter(r["split"] for r in split_rows)
    license_counts = Counter(r["license_category"] for r in split_rows)
    summary = {
        "license_tier": license_tier,
        "source_manifest": str(manifest_path.relative_to(PROJECT_ROOT)),
        "output_manifest": str(split_csv.relative_to(PROJECT_ROOT)) if split_csv.is_relative_to(PROJECT_ROOT) else str(split_csv),
        "seed": seed,
        "dhash_threshold": dhash_threshold,
        "max_per_class": max_per_class,
        "total_classes_present": len(samples_by_class),
        "total_included": len(split_rows),
        "split_counts": dict(split_counts),
        "license_categories_present": dict(license_counts),
        "excluded_count": len(excluded),
        "excluded_reasons": dict(Counter(e["reason"].split(":")[0] for e in excluded)),
        "leakage_checks_passed": True,
        "per_class_counts": per_class_counts,
    }
    (output_dir / "split_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    with (output_dir / "image_rejections.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["path", "reason"])
        writer.writeheader()
        writer.writerows([e for e in excluded if e["reason"].startswith(("oversized_image", "corrupt_image"))])
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare 60-class train/val/test splits.")
    parser.add_argument("--license-tier", choices=list(MANIFEST_BY_TIER), default="commercial")
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--dhash-threshold", type=int, default=4)
    parser.add_argument("--max-per-class", type=int, default=None)
    parser.add_argument("--skip-image-decode", action="store_true")
    args = parser.parse_args()

    summary = prepare_splits(
        license_tier=args.license_tier,
        output_dir=args.output_dir,
        seed=args.seed,
        dhash_threshold=args.dhash_threshold,
        max_per_class=args.max_per_class,
        verify_images=not args.skip_image_decode,
    )
    print(json.dumps({k: v for k, v in summary.items() if k != "per_class_counts"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
