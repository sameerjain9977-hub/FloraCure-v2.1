"""Resumable FloraCure image collector for the registered plant classes.

The collector treats the selected folders as the source of truth for files and
the manifest as the source of truth for accepted labels and attribution. It
never replaces an existing image path. CC-ND, ARR, and unrecognized licenses
are recorded in license_quarantine.csv without downloading their image bytes.
"""

import argparse
import csv
import datetime
import io
import json
import os
import re
import ssl
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Tuple

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.dataset_tools.quality.blur_exposure import analyze_exposure_and_blur
from backend.app.dataset_tools.quality.deduplication import compute_hashes, hamming_distance

DATASETS_DIR = PROJECT_ROOT / "datasets"
SELECTED_DIR = DATASETS_DIR / "selected"
QUARANTINE_DIR = DATASETS_DIR / "quarantine"
METADATA_DIR = DATASETS_DIR / "metadata"
MANIFEST_CSV = METADATA_DIR / "image_manifest.csv"
LOG_CSV = METADATA_DIR / "pilot_download_log.csv"
LICENSE_QUARANTINE_CSV = METADATA_DIR / "license_quarantine.csv"
PROGRESS_CSV = METADATA_DIR / "batch_progress.csv"
LOCK_FILE = METADATA_DIR / ".batch_collector.lock"
SPECIES_CACHE = (
    METADATA_DIR / "resolved_species_cache.json"
    if (METADATA_DIR / "resolved_species_cache.json").exists()
    else PROJECT_ROOT / "resolved_species_cache.json"
)

INAT_DATASET_KEY = "50c9509d-22c7-4a22-a47d-8c48425ef4a7"
HEADERS = {"User-Agent": "FloraCure-DatasetCollector/3.0 (Academic research project)"}
REGULAR_TARGET = 50
SCARCE_TARGET = 30
COMMERCIAL_TARGET = 10
MAX_IMAGE_ATTEMPTS_PER_SOURCE = 12
ALLOWED_LICENSE_GROUPS = {"CC0", "CC-BY", "CC-BY-SA"}
LICENSE_GROUPS = ALLOWED_LICENSE_GROUPS | {"CC-BY-NC"}
MAX_IMAGE_PIXELS = 40_000_000
try:
    import certifi
    HTTPS_CONTEXT = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    HTTPS_CONTEXT = ssl.create_default_context(cafile="/etc/ssl/cert.pem")

MANIFEST_FIELDS = [
    "image_id", "species_id", "common_name", "accepted_scientific_name",
    "source_dataset", "source_record_id", "original_url", "local_path",
    "exact_license", "license_url", "license_category",
    "commercial_use_allowed", "attribution_creator", "download_date",
    "width", "height", "file_size_bytes", "md5_hash", "dhash",
    "duplicate_status", "quality_status", "blur_score",
    "verification_status", "dataset_split",
]
LOG_FIELDS = [
    "log_id", "timestamp", "species", "source_dataset", "source_record_id",
    "image_url", "status", "rejection_reason", "http_status", "file_size_bytes",
]
QUARANTINE_FIELDS = [
    "timestamp", "species_id", "species", "source_dataset", "source_record_id",
    "image_url", "exact_license", "license_url", "creator", "reason",
    "image_downloaded",
]
PROGRESS_FIELDS = [
    "timestamp", "batch", "species_id", "species", "verified_count",
    "target", "remaining", "status",
]


def _resolve_path(path_text: str) -> Path:
    path = Path(path_text)
    return path if path.is_absolute() else PROJECT_ROOT / path


def classify_license(raw_license: str, source: str = "") -> Tuple[Optional[str], str]:
    """Return (allowed license group, reason). Never guesses an unknown license.

    GBIF license values are retained verbatim in the manifest. iNaturalist's
    photo ``license_code`` is retained verbatim because that is the exact value
    exposed by that source; no version is invented when the API omits one.
    """
    raw = (raw_license or "").strip()
    if not raw:
        return None, "Unknown or missing license"
    value = raw.lower().strip().replace("_", "-")
    compact = re.sub(r"\s+", " ", value)

    if "arr" in compact or "all rights reserved" in compact:
        return None, "ARR / All Rights Reserved"
    if "by-nc-nd" in compact or "by-nc-nd" in compact.replace(" ", "-"):
        return None, "CC BY-NC-ND is outside the permitted license set"
    if "by-nd" in compact or "by-nd" in compact.replace(" ", "-"):
        return None, "CC BY-ND is outside the permitted license set"
    if "by-nc-sa" in compact or "by-nc-sa" in compact.replace(" ", "-"):
        return None, "CC BY-NC-SA is outside the permitted license set"

    # iNaturalist exposes a controlled photo license_code such as ``cc-by``.
    inat_codes = {"cc0": "CC0", "0": "CC0", "zero": "CC0",
                  "cc-by": "CC-BY", "cc-by-sa": "CC-BY-SA",
                  "cc-by-nc": "CC-BY-NC", "by": "CC-BY",
                  "by-sa": "CC-BY-SA", "by-nc": "CC-BY-NC"}
    if source == "iNaturalist" and value in inat_codes:
        group = inat_codes[value]
        if group in LICENSE_GROUPS:
            return group, ""

    # Prefer a canonical Creative Commons URL, which carries the version.
    url_match = re.search(
        r"creativecommons\.org/(?:licenses/(by-nc|by-sa|by-nc-sa|by-nd|by-nc-nd|by)/([0-9.]+)|publicdomain/zero/([0-9.]+))",
        value,
    )
    if url_match:
        family = url_match.group(1)
        version = url_match.group(3) if family is None else url_match.group(2)
        if family is None:
            if version == "1.0":
                return "CC0", ""
            return None, "CC0 URL version is missing or not recognized"
        group = {"by": "CC-BY", "by-sa": "CC-BY-SA", "by-nc": "CC-BY-NC"}.get(family)
        if group in LICENSE_GROUPS and version:
            return group, ""
        if group in LICENSE_GROUPS:
            return None, f"License version is missing for {group}"
        return None, f"License family {family.upper()} is outside the permitted set"

    # Also accept exact source text such as "CC BY 4.0" or "CC0 1.0".
    if re.search(r"\bcc\s*0\b|\bcc0\b|\bzero\b", compact):
        version_match = re.search(r"\bcc\s*0\s*([1-9](?:\.\d+)?)\b|\bcc0\s*([1-9](?:\.\d+)?)\b", compact)
        version = next((part for part in version_match.groups() if part), "") if version_match else ""
        if version == "1.0":
            return "CC0", ""
        return None, "CC0 version is missing or not recognized"
    family_match = re.search(r"\bcc\s*[- ]?by(?:\s*[- ]?(nc|sa))?\b", compact)
    if family_match:
        suffix = family_match.group(1)
        version_match = re.match(r"\s*([1-4](?:\.\d+)?)\b", compact[family_match.end():])
        group = {None: "CC-BY", "sa": "CC-BY-SA", "nc": "CC-BY-NC"}.get(suffix)
        if group and version_match:
            return group, ""
        return None, "License version is missing or not recognized"
    return None, "Unrecognized license"


class CollectionLock:
    """Prevent concurrent repaired collectors from writing the same dataset."""
    def __enter__(self):
        METADATA_DIR.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(str(LOCK_FILE), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as exc:
            raise RuntimeError(
                f"Collection lock exists at {LOCK_FILE}; verify no collector is running "
                "before removing a stale lock."
            ) from exc
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(f"pid={os.getpid()}\nstarted={datetime.datetime.now(datetime.timezone.utc).isoformat()}\n")
            stream.flush()
            os.fsync(stream.fileno())
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            LOCK_FILE.unlink()
        except FileNotFoundError:
            pass


class BatchCollector:
    def __init__(self):
        self.collected_hashes = set()
        self.collected_dhashes = []
        self.existing_counts = {}
        self.verified_paths = set()
        self.next_suffix = {}
        self.existing_source_keys = set()
        self.attempted_source_keys = set()
        self.quarantined_keys = set()
        self.stats = {"attempts": 0, "downloads_ok": 0, "rejections_quality": 0,
                      "rejections_duplicate": 0, "rejections_license": 0,
                      "failed_http": 0, "total_bytes": 0}
        self._load_existing_manifest()
        self._load_existing_log_id()
        self._load_attempted_sources()
        self._load_license_quarantine()

    def _load_existing_manifest(self):
        rows = []
        if MANIFEST_CSV.exists():
            with MANIFEST_CSV.open("r", newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))

        by_path = {}
        for row in rows:
            path_text = row.get("local_path", "")
            if path_text:
                path = _resolve_path(path_text)
                by_path.setdefault(path.resolve(), []).append(row)
            self.existing_source_keys.add((row.get("source_dataset", ""),
                                           row.get("source_record_id", ""),
                                           row.get("original_url", "")))
            if row.get("verification_status") == "quarantined":
                self.quarantined_keys.add((row.get("source_dataset", ""),
                                           row.get("source_record_id", ""),
                                           row.get("original_url", "")))

        # Scan the selected tree so orphan files and manifest-mismatched files
        # remain protected from duplicate downloads and filename replacement.
        for path in SELECTED_DIR.rglob("*") if SELECTED_DIR.exists() else ():
            if not path.is_file():
                continue
            try:
                with Image.open(path) as image:
                    if image.width * image.height > MAX_IMAGE_PIXELS:
                        self._log_rejected_existing(path, image.width, image.height)
                        continue
                    image.load()
                    width, height = image.size
                md5_hash, _sha_hash, dhash = compute_hashes(path)
            except Exception as exc:
                print(f"WARN unreadable existing image (preserved): {path}: {exc}", flush=True)
                continue
            self.collected_hashes.add(md5_hash)
            self.collected_dhashes.append((dhash, str(path)))

            matched_rows = by_path.get(path.resolve(), [])
            accepted = False
            for row in matched_rows:
                group, _ = classify_license(row.get("exact_license", ""), row.get("source_dataset", ""))
                if (row.get("verification_status") not in {"approved", "pilot_approved"}
                        or group not in ALLOWED_LICENSE_GROUPS
                        or str(row.get("commercial_use_allowed", "")).lower() != "true"):
                    continue
                if row.get("md5_hash") and row["md5_hash"].lower() != md5_hash:
                    continue
                if row.get("width") and row["width"] != str(width):
                    continue
                if row.get("height") and row["height"] != str(height):
                    continue
                accepted = True
            if accepted:
                class_names = {row.get("common_name", "") for row in matched_rows
                               if row.get("verification_status") in {"approved", "pilot_approved"}}
                if len(class_names) == 1:
                    species_name = next(iter(class_names))
                    self.verified_paths.add(path.resolve())
                    self.existing_counts[species_name] = self.existing_counts.get(species_name, 0) + 1
                else:
                    print(f"WARN image has conflicting manifest classes; excluded from target count: {path}",
                          flush=True)

        # Allocate new suffixes above every existing name or manifest ID.
        for path in SELECTED_DIR.rglob("*") if SELECTED_DIR.exists() else ():
            match = re.match(r"FLORA_(\d+)_.*_(\d+)\.[^.]+$", path.name)
            if path.is_file() and match:
                species_id, suffix = int(match.group(1)), int(match.group(2))
                self.next_suffix[species_id] = max(self.next_suffix.get(species_id, 0), suffix)
        for row in rows:
            match = re.match(r"FLORA_(\d+)_.*_(\d+)$", row.get("image_id", ""))
            if match:
                species_id, suffix = int(match.group(1)), int(match.group(2))
                self.next_suffix[species_id] = max(self.next_suffix.get(species_id, 0), suffix)

        print("Existing verified selected counts:", self.existing_counts, flush=True)

    @staticmethod
    def _log_rejected_existing(path: Path, width: int, height: int) -> None:
        audit_path = METADATA_DIR / "image_rejections.csv"
        new_file = not audit_path.exists() or audit_path.stat().st_size == 0
        with audit_path.open("a", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            if new_file:
                writer.writerow(["path", "reason"])
            writer.writerow([str(path.relative_to(PROJECT_ROOT)),
                             f"oversized image {width}x{height} exceeds {MAX_IMAGE_PIXELS} pixels"])

    def _load_existing_log_id(self):
        self.next_log_id = 1
        if not LOG_CSV.exists():
            return
        with LOG_CSV.open("r", newline="", encoding="utf-8") as stream:
            for row in csv.DictReader(stream):
                match = re.search(r"(\d+)$", row.get("log_id", ""))
                if match:
                    self.next_log_id = max(self.next_log_id, int(match.group(1)) + 1)

    def _load_attempted_sources(self):
        if not LOG_CSV.exists():
            return
        with LOG_CSV.open("r", newline="", encoding="utf-8") as stream:
            for row in csv.DictReader(stream):
                key = (row.get("source_dataset", ""), row.get("source_record_id", ""),
                       row.get("image_url", ""))
                if all(key):
                    self.attempted_source_keys.add(key)

    def _load_license_quarantine(self):
        if LICENSE_QUARANTINE_CSV.exists():
            with LICENSE_QUARANTINE_CSV.open("r", newline="", encoding="utf-8") as stream:
                for row in csv.DictReader(stream):
                    self.quarantined_keys.add((row.get("source_dataset", ""),
                                               row.get("source_record_id", ""),
                                               row.get("image_url", "")))

    def log_progress(self, batch: int, sp_info: Dict[str, Any], count: int,
                     target: int, status: str):
        is_new = not PROGRESS_CSV.exists() or PROGRESS_CSV.stat().st_size == 0
        with PROGRESS_CSV.open("a", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            if is_new:
                writer.writerow(PROGRESS_FIELDS)
            writer.writerow([
                datetime.datetime.now(datetime.timezone.utc).isoformat(), batch,
                sp_info["species_id"], sp_info["common_name"], count, target,
                max(0, target - count), status,
            ])
            stream.flush()

    def log_attempt(self, species: str, source: str, record_id: str, url: str,
                    status: str, reason: str = "", http_status: int = 200, size: int = 0):
        self.stats["attempts"] += 1
        timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        log_id = f"LOG_{self.next_log_id:06d}"
        self.next_log_id += 1
        is_new = not LOG_CSV.exists() or LOG_CSV.stat().st_size == 0
        with LOG_CSV.open("a", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            if is_new:
                writer.writerow(LOG_FIELDS)
            writer.writerow([log_id, timestamp, species, source, record_id, url,
                             status, reason, http_status, size])
            stream.flush()
        if source and record_id and url:
            self.attempted_source_keys.add((source, record_id, url))

    def _record_license_quarantine(self, sp_info: Dict[str, Any], source: str,
                                   source_id: str, image_url: str, raw_license: str,
                                   license_url: str, creator: str, reason: str):
        key = (source, source_id, image_url)
        if key in self.quarantined_keys:
            return
        self.quarantined_keys.add(key)
        is_new = not LICENSE_QUARANTINE_CSV.exists() or LICENSE_QUARANTINE_CSV.stat().st_size == 0
        with LICENSE_QUARANTINE_CSV.open("a", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            if is_new:
                writer.writerow(QUARANTINE_FIELDS)
            writer.writerow([
                datetime.datetime.now(datetime.timezone.utc).isoformat(),
                sp_info["species_id"], sp_info["common_name"], source, source_id,
                image_url, raw_license, license_url, creator, reason, "no",
            ])
            stream.flush()
        self.stats["rejections_license"] += 1
        self.log_attempt(sp_info["common_name"], source, source_id, image_url,
                         "QUARANTINED_LICENSE", reason, 200, 0)

    def fetch_url(self, url: str, timeout: int = 10) -> Optional[bytes]:
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=HTTPS_CONTEXT) as response:
                if response.status == 200:
                    return response.read()
        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            return None
        return None

    def _download_candidates(self, candidates: Iterable[Dict[str, Any]],
                             sp_info: Dict[str, Any], source: str, needed: int) -> int:
        unique_candidates = {}
        for candidate in candidates:
            key = (source, candidate["source_id"], candidate["url"])
            if key not in self.existing_source_keys and key not in self.attempted_source_keys:
                unique_candidates.setdefault(candidate["url"], candidate)
        candidates = list(unique_candidates.values())
        if needed <= 0 or not candidates:
            return 0
        success_count = 0
        executor = ThreadPoolExecutor(max_workers=5)
        # Bound per-species source work; source/API failures must not stall the
        # complete 60-species pass. Re-runs resume through unseen source records.
        attempt_cap = min(max(needed, 4), MAX_IMAGE_ATTEMPTS_PER_SOURCE)
        futures = {executor.submit(self.fetch_url, candidate["url"]): candidate
                   for candidate in candidates[:attempt_cap]}
        try:
            for future in as_completed(futures):
                if success_count >= needed:
                    break
                candidate = futures[future]
                image_bytes = future.result()
                if not image_bytes:
                    self.log_attempt(sp_info["common_name"], source,
                                     candidate["source_id"], candidate["url"],
                                     "FAILED_HTTP", "HTTP error or connection timeout", 0, 0)
                    self.stats["failed_http"] += 1
                    continue
                if self.process_and_save(
                    image_bytes, sp_info, source, candidate["source_id"],
                    candidate["url"], candidate["exact_license"],
                    candidate["license_url"], candidate["attribution_creator"],
                    candidate["commercial_allowed"],
                ):
                    success_count += 1
        finally:
            for future in futures:
                future.cancel()
            executor.shutdown(wait=True, cancel_futures=True)
        return success_count

    def process_and_save(self, img_bytes: bytes, sp_info: Dict[str, Any],
                         source_dataset: str, source_record_id: str,
                         original_url: str, exact_license: str,
                         license_url: str, attribution_creator: str,
                         commercial_allowed: bool) -> bool:
        if not img_bytes or len(img_bytes) < 100:
            self.log_attempt(sp_info["common_name"], source_dataset, source_record_id,
                             original_url, "REJECTED_QUALITY", "Empty/tiny payload (<100B)", 200,
                             len(img_bytes or b""))
            self.stats["rejections_quality"] += 1
            return False

        group, reason = classify_license(exact_license, source_dataset)
        if group not in ALLOWED_LICENSE_GROUPS:
            self._record_license_quarantine(sp_info, source_dataset, source_record_id,
                                            original_url, exact_license, license_url,
                                            attribution_creator, reason or "License outside allowlist")
            return False

        try:
            with Image.open(io.BytesIO(img_bytes)) as image:
                if image.width * image.height > MAX_IMAGE_PIXELS:
                    self.log_attempt(sp_info["common_name"], source_dataset, source_record_id,
                                     original_url, "REJECTED_OVERSIZED",
                                     f"{image.width}x{image.height} exceeds {MAX_IMAGE_PIXELS} pixels",
                                     200, len(img_bytes))
                    self.stats["rejections_quality"] += 1
                    return False
                image.load()
                width, height = image.size
                aspect = width / height if height else 0
                if width < 224 or height < 224 or aspect < 0.33 or aspect > 3.0:
                    self.log_attempt(sp_info["common_name"], source_dataset, source_record_id,
                                     original_url, "REJECTED_QUALITY",
                                     f"Unsupported dimensions/aspect: {width}x{height}", 200, len(img_bytes))
                    self.stats["rejections_quality"] += 1
                    return False
                if width > 1280 or height > 1280:
                    scale = 1024 / max(width, height)
                    image = image.resize((max(1, int(width * scale)), max(1, int(height * scale))),
                                         Image.Resampling.LANCZOS)
                    width, height = image.size
                if image.mode != "RGB":
                    image = image.convert("RGB")
                output = io.BytesIO()
                image.save(output, format="JPEG", quality=85, optimize=True)
                final_bytes = output.getvalue()
        except Exception as exc:
            self.log_attempt(sp_info["common_name"], source_dataset, source_record_id,
                             original_url, "REJECTED_QUALITY", f"Corrupt image stream: {exc}", 200,
                             len(img_bytes))
            self.stats["rejections_quality"] += 1
            return False

        temp_dir = DATASETS_DIR / "candidates" / "temp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_name = None
        try:
            with tempfile.NamedTemporaryFile(mode="wb", suffix=".jpg", prefix="flora_",
                                             dir=temp_dir, delete=False) as stream:
                temp_name = Path(stream.name)
                stream.write(final_bytes)
                stream.flush()
                os.fsync(stream.fileno())

            blur_ok, blur_message, blur_info = analyze_exposure_and_blur(
                temp_name, blur_threshold=60.0, dark_threshold=25.0, bright_threshold=235.0
            )
            if blur_info.get("pct_overexposed", 0) > 75.0 or not blur_ok:
                reason = (f"Overexposed herbarium scan ({blur_info['pct_overexposed']:.1f}% highlights)"
                          if blur_info.get("pct_overexposed", 0) > 75.0 else f"Blur/Exposure: {blur_message}")
                self.log_attempt(sp_info["common_name"], source_dataset, source_record_id,
                                 original_url, "REJECTED_QUALITY", reason, 200, len(final_bytes))
                self.stats["rejections_quality"] += 1
                return False

            md5_hash, _sha_hash, dhash = compute_hashes(temp_name)
            if md5_hash in self.collected_hashes:
                self.log_attempt(sp_info["common_name"], source_dataset, source_record_id,
                                 original_url, "REJECTED_DUPLICATE", "Exact MD5 duplicate", 200,
                                 len(final_bytes))
                self.stats["rejections_duplicate"] += 1
                return False
            for old_dhash, _old_path in self.collected_dhashes:
                if hamming_distance(dhash, old_dhash) <= 4:
                    self.log_attempt(sp_info["common_name"], source_dataset, source_record_id,
                                     original_url, "REJECTED_DUPLICATE", "Near duplicate (dHash distance <= 4)",
                                     200, len(final_bytes))
                    self.stats["rejections_duplicate"] += 1
                    return False

            species_id = int(sp_info["species_id"])
            self.next_suffix[species_id] = self.next_suffix.get(species_id, 0) + 1
            suffix = self.next_suffix[species_id]
            image_id = f"FLORA_{species_id:02d}_{sp_info['folder_name']}_{suffix:04d}"
            target_dir = SELECTED_DIR / sp_info["folder_name"]
            target_dir.mkdir(parents=True, exist_ok=True)
            target_path = target_dir / f"{image_id}.jpg"
            # Exclusive creation prevents accidental replacement even if a
            # stale/orphan file uses the next suffix.
            while True:
                try:
                    fd = os.open(str(target_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
                    break
                except FileExistsError:
                    self.next_suffix[species_id] += 1
                    suffix = self.next_suffix[species_id]
                    image_id = f"FLORA_{species_id:02d}_{sp_info['folder_name']}_{suffix:04d}"
                    target_path = target_dir / f"{image_id}.jpg"
            with os.fdopen(fd, "wb") as stream:
                stream.write(final_bytes)
                stream.flush()
                os.fsync(stream.fileno())

            accepted_count = self.existing_counts.get(sp_info["common_name"], 0) + 1
            split = "val" if accepted_count % 10 == 8 else "test" if accepted_count % 10 == 9 else "train"
            license_category = "open_commercial"
            is_new = not MANIFEST_CSV.exists() or MANIFEST_CSV.stat().st_size == 0
            try:
                with MANIFEST_CSV.open("a", newline="", encoding="utf-8") as stream:
                    writer = csv.writer(stream)
                    if is_new:
                        writer.writerow(MANIFEST_FIELDS)
                    writer.writerow([
                        image_id, species_id, sp_info["common_name"], sp_info["scientific_name"],
                        source_dataset, source_record_id, original_url,
                        target_path.relative_to(PROJECT_ROOT).as_posix(), exact_license,
                        license_url, license_category, commercial_allowed,
                        attribution_creator, datetime.date.today().isoformat(), width, height,
                        len(final_bytes), md5_hash, dhash, "unique", "passed",
                        round(blur_info.get("blur_score", 0), 2), "approved", split,
                    ])
                    stream.flush()
                    os.fsync(stream.fileno())
            except Exception as exc:
                self.log_attempt(sp_info["common_name"], source_dataset, source_record_id,
                                 original_url, "FAILED_MANIFEST", str(exc), 0, len(final_bytes))
                return False

            self.collected_hashes.add(md5_hash)
            self.collected_dhashes.append((dhash, str(target_path)))
            self.existing_counts[sp_info["common_name"]] = accepted_count
            self.verified_paths.add(target_path.resolve())
            self.existing_source_keys.add((source_dataset, source_record_id, original_url))
            self.stats["downloads_ok"] += 1
            self.stats["total_bytes"] += len(final_bytes)
            self.log_attempt(sp_info["common_name"], source_dataset, source_record_id,
                             original_url, "SUCCESS", "Quality approved and manifest recorded",
                             200, len(final_bytes))
            return True
        finally:
            if temp_name is not None:
                try:
                    temp_name.unlink()
                except FileNotFoundError:
                    pass

    def collect_inaturalist_for_species(self, sp_info: Dict[str, Any], needed: int) -> int:
        if needed <= 0:
            return 0
        query = urllib.parse.urlencode({
            "taxon_id": sp_info["inat_taxon_id"], "quality_grade": "research",
            "photos": "true", "per_page": 100, "order_by": "votes",
        })
        url = f"https://api.inaturalist.org/v1/observations?{query}"
        try:
            request = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(request, timeout=12, context=HTTPS_CONTEXT) as response:
                payload = json.loads(response.read())
        except Exception as exc:
            print(f"iNaturalist query failed for {sp_info['common_name']}: {exc}", flush=True)
            return 0

        candidates = []
        for observation in payload.get("results", []):
            obs_id = str(observation.get("id", ""))
            user = observation.get("user", {})
            creator = user.get("name") or user.get("login") or "Unknown creator"
            observation_url = f"https://www.inaturalist.org/observations/{obs_id}"
            for photo in observation.get("photos", []):
                photo_url = photo.get("url", "")
                if not photo_url:
                    continue
                photo_url = photo_url.replace("square.jpg", "large.jpg").replace("square.jpeg", "large.jpeg")
                raw_license = photo.get("license_code") or ""
                license_url = photo.get("license_url") or ""
                group, reason = classify_license(raw_license, "iNaturalist")
                if group not in ALLOWED_LICENSE_GROUPS:
                    self._record_license_quarantine(sp_info, "iNaturalist", obs_id, photo_url,
                                                    raw_license, license_url, creator,
                                                    reason or "License outside allowlist")
                    continue
                width, height = int(photo.get("width") or 0), int(photo.get("height") or 0)
                if width and height and width * height > MAX_IMAGE_PIXELS:
                    self.log_attempt(sp_info["common_name"], "iNaturalist", obs_id, photo_url,
                                     "REJECTED_OVERSIZED", f"metadata dimensions {width}x{height} exceed pixel limit", 200, 0)
                    continue
                candidates.append({
                    "url": photo_url, "source_id": obs_id, "exact_license": raw_license,
                    "license_url": license_url,
                    "attribution_creator": f"{creator}; iNaturalist observation {observation_url}",
                    "commercial_allowed": True,
                })
        return self._download_candidates(candidates, sp_info, "iNaturalist", needed)

    def collect_gbif_for_species(self, sp_info: Dict[str, Any], needed: int) -> int:
        if needed <= 0:
            return 0
        taxon_key = sp_info["gbif_taxon_key"]
        facet_url = "https://api.gbif.org/v1/occurrence/search?" + urllib.parse.urlencode({
            "taxonKey": taxon_key, "mediaType": "StillImage", "facet": "datasetKey", "limit": 0,
        })
        try:
            request = urllib.request.Request(facet_url, headers=HEADERS)
            with urllib.request.urlopen(request, timeout=12, context=HTTPS_CONTEXT) as response:
                facet_data = json.loads(response.read())
            facets = facet_data.get("facets", [{}])[0].get("counts", [])
            dataset_keys = [facet["name"] for facet in facets if facet.get("name") != INAT_DATASET_KEY]
        except Exception as exc:
            print(f"GBIF facet query failed for {sp_info['common_name']}: {exc}", flush=True)
            return 0

        candidates = []
        for dataset_key in dataset_keys[:5]:
            if len(candidates) >= max(needed * 3, 10):
                break
            occ_url = "https://api.gbif.org/v1/occurrence/search?" + urllib.parse.urlencode({
                "taxonKey": taxon_key, "datasetKey": dataset_key,
                "mediaType": "StillImage", "limit": 100,
            })
            try:
                request = urllib.request.Request(occ_url, headers=HEADERS)
                with urllib.request.urlopen(request, timeout=12, context=HTTPS_CONTEXT) as response:
                    data = json.loads(response.read())
            except Exception:
                continue
            for record in data.get("results", []):
                occurrence_id = str(record.get("key", ""))
                dataset_name = record.get("datasetName") or dataset_key
                for media in record.get("media", []):
                    image_url = media.get("identifier", "")
                    if not image_url.startswith(("http://", "https://")) or image_url.endswith("/manifest"):
                        continue
                    raw_license = media.get("license") or ""
                    license_url = raw_license if raw_license.lower().startswith("http") else ""
                    creator = (media.get("creator") or record.get("rightsHolder") or
                               record.get("recordedBy") or "Unknown creator")
                    group, reason = classify_license(raw_license, "GBIF")
                    if group not in ALLOWED_LICENSE_GROUPS:
                        self._record_license_quarantine(sp_info, "GBIF", occurrence_id,
                                                        image_url, raw_license, license_url,
                                                        creator, reason or "License outside allowlist")
                        continue
                    width, height = int(media.get("width") or 0), int(media.get("height") or 0)
                    if width and height and width * height > MAX_IMAGE_PIXELS:
                        self.log_attempt(sp_info["common_name"], "GBIF", occurrence_id, image_url,
                                         "REJECTED_OVERSIZED", f"metadata dimensions {width}x{height} exceed pixel limit", 200, 0)
                        continue
                    candidates.append({
                        "url": image_url, "source_id": occurrence_id,
                        "exact_license": raw_license, "license_url": license_url,
                        "attribution_creator": (
                            f"{creator}; GBIF occurrence https://www.gbif.org/occurrence/{occurrence_id}; "
                            f"dataset {dataset_name}"
                        ),
                        "commercial_allowed": True,
                    })
                    if len(candidates) >= max(needed * 3, 10):
                        break
                if len(candidates) >= max(needed * 3, 10):
                    break
        return self._download_candidates(candidates, sp_info, "GBIF", needed)

    def collect_species(self, sp_info: Dict[str, Any], target_total: int):
        current = self.existing_counts.get(sp_info["common_name"], 0)
        needed = max(0, target_total - current)
        batch = (int(sp_info["species_id"]) // 10) + 1
        self.log_progress(batch, sp_info, current, target_total, "STARTED")
        print(f"\n>>> [{sp_info['species_id']:02d}] {sp_info['common_name']}: "
              f"verified={current}, target={target_total}, needed={needed}", flush=True)
        if needed <= 0:
            print("    Target already met; skipping downloads.", flush=True)
            self.log_progress(batch, sp_info, current, target_total, "TARGET_MET")
            return
        added = self.collect_inaturalist_for_species(sp_info, needed)
        remaining = max(0, target_total - self.existing_counts.get(sp_info["common_name"], 0))
        if remaining:
            added += self.collect_gbif_for_species(sp_info, remaining)
        total = self.existing_counts.get(sp_info["common_name"], 0)
        print(f"    Added {added}; verified total now {total}; remaining {max(0, target_total-total)}.",
              flush=True)
        self.log_progress(batch, sp_info, total, target_total,
                          "TARGET_MET" if total >= target_total else "SOURCE_LIMIT_OR_SHORTFALL")

    def run_batch(self, start_idx: int, end_idx: int):
        with SPECIES_CACHE.open("r", encoding="utf-8") as stream:
            species_rows = json.load(stream)
        end_idx = min(end_idx, len(species_rows))
        print(f"\nSTARTING BATCH: species IDs {start_idx}–{end_idx - 1}", flush=True)
        self.run_species_ids(range(start_idx, end_idx), species_rows)

    def run_species_ids(self, species_ids, species_rows=None):
        if species_rows is None:
            with SPECIES_CACHE.open("r", encoding="utf-8") as stream:
                species_rows = json.load(stream)
        for species_id in species_ids:
            row = species_rows[species_id]
            common_name = row["common_name"]
            folder_name = common_name.replace(" ", "_").replace("/", "_")
            sp_info = {
                "species_id": species_id, "common_name": common_name,
                "scientific_name": row["accepted_scientific_name"],
                "folder_name": folder_name,
                "inat_taxon_id": row["inaturalist_taxon_id"],
                "gbif_taxon_key": row["gbif_taxon_key"],
            }
            try:
                self.collect_species(sp_info, COMMERCIAL_TARGET)
            except Exception as exc:
                print(f"ERROR {common_name}: {type(exc).__name__}: {exc}; continuing to next species",
                      flush=True)
                self.log_progress((species_id // 10) + 1, sp_info,
                                  self.existing_counts.get(common_name, 0),
                                  COMMERCIAL_TARGET, "ERROR_CONTINUED")


def main():
    global REGULAR_TARGET, SCARCE_TARGET, COMMERCIAL_TARGET
    parser = argparse.ArgumentParser(description="Resumable FloraCure dataset collector")
    parser.add_argument("--batch", type=int, help="Ten-species batch number, starting at 1")
    parser.add_argument("--all", action="store_true", help="Continue through all batches")
    parser.add_argument("--regular-target", type=int, default=REGULAR_TARGET,
                        help="Target verified images for ordinary species (default: 50)")
    parser.add_argument("--scarce-target", type=int, default=SCARCE_TARGET,
                        help="Target verified images for data-scarce species (default: 30)")
    parser.add_argument("--commercial-target", type=int, default=COMMERCIAL_TARGET,
                        help="Minimum CC0/CC-BY/CC-BY-SA images per class (default: 10)")
    args = parser.parse_args()
    if not args.batch and not args.all:
        parser.error("specify --batch N or --all")
    if args.regular_target < 1 or args.scarce_target < 1 or args.commercial_target < 1:
        parser.error("targets must be positive")

    REGULAR_TARGET, SCARCE_TARGET = args.regular_target, args.scarce_target
    COMMERCIAL_TARGET = args.commercial_target
    with SPECIES_CACHE.open("r", encoding="utf-8") as stream:
        species_count = len(json.load(stream))
    batch_count = (species_count + 9) // 10
    if args.batch and not 1 <= args.batch <= batch_count:
        parser.error(f"batch must be between 1 and {batch_count}")

    try:
        with CollectionLock():
            collector = BatchCollector()
            with SPECIES_CACHE.open("r", encoding="utf-8") as stream:
                species_rows = json.load(stream)
            # Prioritize species below the commercial minimum, then preserve ID order.
            ordered_ids = sorted(range(species_count), key=lambda i: (
                collector.existing_counts.get(species_rows[i]["common_name"], 0) >= COMMERCIAL_TARGET,
                collector.existing_counts.get(species_rows[i]["common_name"], 0), i))
            selected = ordered_ids if args.all else [i for i in range((args.batch - 1) * 10,
                                                                       min(args.batch * 10, species_count))]
            for offset in range(0, len(selected), 10):
                collector.run_species_ids(selected[offset:offset + 10], species_rows)
    except KeyboardInterrupt:
        print("Interrupted. Completed image/manifest records remain; rerun the same batch to resume.",
              flush=True)
    except Exception as exc:
        print(f"Collection stopped safely: {exc}", flush=True)
        raise


if __name__ == "__main__":
    main()
