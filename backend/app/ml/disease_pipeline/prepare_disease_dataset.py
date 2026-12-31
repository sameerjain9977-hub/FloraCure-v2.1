"""Download a compact, reproducible CC0-1.0 PlantVillage subset and build
strictly deduplicated train / val / test splits for FloraCure's plant disease classifier.

Attribution & License:
- Source: Hughes & Salathe (2015), PlantVillage Dataset (spMohanty/PlantVillage-Dataset/raw/color)
- License: CC0 1.0 Universal (Public Domain Dedication; verified commercial-compatible)
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import sys
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[4]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.data.disease_labels import DISEASE_CLASSES
from backend.app.dataset_tools.quality.deduplication import compute_hashes, hamming_distance

DISEASE_DIR = PROJECT_ROOT / "datasets/disease"
RAW_DIR = DISEASE_DIR / "selected"
META_DIR = DISEASE_DIR / "metadata"
TREE_CACHE_PATH = META_DIR / "plantvillage_tree_cache.json"

GITHUB_TREE_URL = "https://api.github.com/repos/spMohanty/PlantVillage-Dataset/contents/raw/color"
RAW_BASE_URL = "https://raw.githubusercontent.com/spMohanty/PlantVillage-Dataset/master/raw/color"
HEADERS = {"User-Agent": "FloraCure-DiseasePipeline/2.1"}

SPLIT_FIELDS = [
    "row_index",
    "class_id",
    "class_key",
    "display_name",
    "source_folder",
    "source_filename",
    "image_path",
    "license",
    "license_url",
    "source_dataset",
    "attribution",
    "md5",
    "dhash",
    "width",
    "height",
    "file_size_bytes",
    "split",
]


def _fetch_json(url: str) -> Any:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_source_index(required_folders: set[str], refresh: bool = False) -> dict[str, list[str]]:
    """Fetch exact filename lists per PlantVillage folder and cache locally."""
    META_DIR.mkdir(parents=True, exist_ok=True)
    cache: dict[str, list[str]] = {}
    if TREE_CACHE_PATH.is_file() and not refresh:
        cache = json.loads(TREE_CACHE_PATH.read_text(encoding="utf-8"))

    missing = sorted(f for f in required_folders if f not in cache)
    if not missing:
        return cache

    root_entries = _fetch_json(GITHUB_TREE_URL)
    folder_shas = {
        item["name"]: item["git_url"]
        for item in root_entries
        if item.get("type") == "dir" and item.get("name") in missing
    }

    for folder_name, git_url in sorted(folder_shas.items()):
        tree_data = _fetch_json(git_url)
        files = [
            entry["path"]
            for entry in tree_data.get("tree", [])
            if entry.get("type") == "blob"
            and entry.get("path", "").lower().endswith((".jpg", ".jpeg", ".png"))
        ]
        cache[folder_name] = sorted(files)
        print(f"  Indexed {folder_name}: {len(files)} images")

    TREE_CACHE_PATH.write_text(json.dumps(cache, indent=2) + "\n", encoding="utf-8")
    return cache


def _download_one(
    class_info: dict[str, Any],
    source_folder: str,
    filename: str,
    dest_path: Path,
) -> dict[str, Any]:
    if dest_path.is_file():
        return {"status": "exists", "path": dest_path, "class_info": class_info, "source_folder": source_folder, "filename": filename}

    encoded_folder = urllib.parse.quote(source_folder, safe="")
    encoded_file = urllib.parse.quote(filename, safe="")
    url = f"{RAW_BASE_URL}/{encoded_folder}/{encoded_file}"
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = resp.read()
        with Image.open(BytesIO(data)) as img:
            img.verify()
        with Image.open(BytesIO(data)) as img2:
            w, h = img2.size
            if min(w, h) < 128:
                return {"status": "rejected_small"}
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        dest_path.write_bytes(data)
        return {"status": "downloaded", "path": dest_path, "class_info": class_info, "source_folder": source_folder, "filename": filename}
    except Exception as exc:
        return {"status": f"error:{exc}"}


def prepare_disease_dataset(
    target_per_class: int = 120,
    seed: int = 42,
    workers: int = 10,
    dhash_threshold: int = 4,
) -> dict[str, Any]:
    """Download balanced CC0 PlantVillage subset, deduplicate, and split 70/15/15."""
    rng = random.Random(seed)
    required_folders = {folder for cls in DISEASE_CLASSES for folder in cls["source_folders"]}
    print(f"Indexing {len(required_folders)} PlantVillage source folders...")
    index = build_source_index(required_folders)

    download_jobs: list[tuple[dict[str, Any], str, str, Path]] = []
    for cls in DISEASE_CLASSES:
        folders = cls["source_folders"]
        # Over-sample slightly (~10%) so post-dedup counts remain balanced
        per_folder_quota = max(1, (int(target_per_class * 1.1) + len(folders) - 1) // len(folders))
        selected_for_class: list[tuple[str, str]] = []
        for sf in folders:
            candidates = list(index.get(sf, []))
            rng.shuffle(candidates)
            for fname in candidates[:per_folder_quota]:
                selected_for_class.append((sf, fname))

        for sf, fname in selected_for_class[: int(target_per_class * 1.15)]:
            safe_name = f"{sf.replace(' ', '_')}__{Path(fname).name}"
            dest = RAW_DIR / cls["key"] / safe_name
            download_jobs.append((cls, sf, fname, dest))

    print(f"Fetching/verifying {len(download_jobs)} candidate images with {workers} workers...")
    verified_candidates: list[dict[str, Any]] = []
    counts = Counter()

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {
            pool.submit(_download_one, cls, sf, fn, dest): (cls, sf, fn, dest)
            for cls, sf, fn, dest in download_jobs
        }
        for fut in as_completed(futures):
            res = fut.result()
            status = res.get("status", "unknown")
            counts[status] += 1
            if status in {"downloaded", "exists"}:
                verified_candidates.append(res)

    print("Download summary:", dict(counts))

    # Deduplicate (exact MD5 + perceptual dHash) deterministically
    verified_candidates.sort(key=lambda r: str(r["path"]))
    seen_md5: set[str] = set()
    seen_dhashes: list[str] = []
    samples_by_class: dict[int, list[dict[str, Any]]] = defaultdict(list)
    excluded = Counter()

    for item in verified_candidates:
        path: Path = item["path"]
        cls = item["class_info"]
        try:
            with Image.open(path) as img:
                img.load()
                w, h = img.size
            md5, _sha, dhash = compute_hashes(path)
        except Exception:
            excluded["corrupt"] += 1
            continue

        if md5 in seen_md5:
            excluded["md5_duplicate"] += 1
            continue
        if dhash and any(hamming_distance(dhash, prev) <= dhash_threshold for prev in seen_dhashes):
            excluded["dhash_near_duplicate"] += 1
            continue

        seen_md5.add(md5)
        if dhash:
            seen_dhashes.append(dhash)

        rel = path.relative_to(PROJECT_ROOT).as_posix()
        samples_by_class[cls["class_id"]].append(
            {
                "class_id": cls["class_id"],
                "class_key": cls["key"],
                "display_name": cls["display_name"],
                "source_folder": item["source_folder"],
                "source_filename": item["filename"],
                "image_path": rel,
                "license": "CC0 1.0",
                "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
                "source_dataset": "PlantVillage (Hughes & Salathe, 2015)",
                "attribution": "PlantVillage Dataset (CC0 1.0 Public Domain Dedication)",
                "md5": md5,
                "dhash": dhash,
                "width": w,
                "height": h,
                "file_size_bytes": path.stat().st_size,
            }
        )

    # Cap each class cleanly to target_per_class and perform stratified 70/15/15 split
    split_rows: list[dict[str, Any]] = []
    per_class_counts: dict[str, dict[str, int]] = {}

    for cls in DISEASE_CLASSES:
        cid = cls["class_id"]
        items = list(samples_by_class[cid])
        rng.shuffle(items)
        items = items[:target_per_class]

        # Stratify by source_folder inside each class so both val & test see all sub-phenotypes
        by_sub = defaultdict(list)
        for it in items:
            by_sub[it["source_folder"]].append(it)

        cls_splits: dict[str, list[dict[str, Any]]] = {"train": [], "val": [], "test": []}
        for sf, sub_items in sorted(by_sub.items()):
            n = len(sub_items)
            n_val = max(1, round(n * 0.15)) if n >= 5 else 0
            n_test = max(1, round(n * 0.15)) if n >= 5 else 0
            n_train = max(1, n - n_val - n_test)
            cls_splits["train"].extend(sub_items[:n_train])
            cls_splits["val"].extend(sub_items[n_train : n_train + n_val])
            cls_splits["test"].extend(sub_items[n_train + n_val : n_train + n_val + n_test])

        per_class_counts[cls["key"]] = {s: len(cls_splits[s]) for s in ("train", "val", "test")}
        for s_name in ("train", "val", "test"):
            for it in cls_splits[s_name]:
                row = dict(it)
                row["split"] = s_name
                split_rows.append(row)

    split_rows.sort(key=lambda r: (r["class_id"], r["split"], r["image_path"]))
    for idx, row in enumerate(split_rows):
        row["row_index"] = idx

    # Leakage assertions (paths and MD5 hashes across splits)
    split_sets = {s: {"md5": set(), "path": set()} for s in ("train", "val", "test")}
    for r in split_rows:
        split_sets[r["split"]]["md5"].add(r["md5"])
        split_sets[r["split"]]["path"].add(r["image_path"])
    for a, b in (("train", "val"), ("train", "test"), ("val", "test")):
        if (split_sets[a]["md5"] & split_sets[b]["md5"]) or (split_sets[a]["path"] & split_sets[b]["path"]):
            raise RuntimeError(f"Leakage detected between {a} and {b}!")

    META_DIR.mkdir(parents=True, exist_ok=True)
    split_csv = META_DIR / "disease_split_manifest.csv"
    with split_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=SPLIT_FIELDS)
        writer.writeheader()
        writer.writerows(split_rows)

    class_map_path = META_DIR / "disease_class_mapping.json"
    class_map_path.write_text(json.dumps(DISEASE_CLASSES, indent=2) + "\n", encoding="utf-8")

    summary = {
        "dataset": "PlantVillage (CC0 1.0) — 8 Botanical Pathology Conditions",
        "license": "CC0 1.0",
        "num_classes": len(DISEASE_CLASSES),
        "total_images": len(split_rows),
        "split_counts": dict(Counter(r["split"] for r in split_rows)),
        "per_class_counts": per_class_counts,
        "excluded_during_dedup": dict(excluded),
        "leakage_checks_passed": True,
        "split_manifest": str(split_csv.relative_to(PROJECT_ROOT)),
        "class_mapping": str(class_map_path.relative_to(PROJECT_ROOT)),
    }
    (META_DIR / "disease_dataset_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare FloraCure CC0 plant disease dataset and splits.")
    parser.add_argument("--target-per-class", type=int, default=120)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--workers", type=int, default=10)
    args = parser.parse_args()

    summary = prepare_disease_dataset(
        target_per_class=args.target_per_class,
        seed=args.seed,
        workers=args.workers,
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
