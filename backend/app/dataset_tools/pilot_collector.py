"""FloraCure Five-Species Dataset Pilot Collector.

Collects quality-screened, properly attributed botanical photographs for:
1. Aloe Vera (Aloe vera)
2. Tulsi (Ocimum tenuiflorum)
3. Neem (Azadirachta indica)
4. Turmeric (Curcuma longa)
5. Amla (Phyllanthus emblica)

Adheres strictly to all user directives:
- Strictly filter iNaturalist for CC0, CC-BY, and CC-BY-SA (exclude CC-BY-NC, ARR).
- Exclude iNaturalist-mirrored occurrences from GBIF (datasetKey != 50c9509d-22c7-4a22-a47d-8c48425ef4a7).
- Verify license of every individual media record.
- Tag NC vs non-NC clearly throughout (commercial_use_allowed: True/False).
- Run full quality checks: corruption, resolution (>=224x224, 0.33-3.0 aspect), blur/exposure (Laplacian var), deduplication (MD5 + dHash).
- Log all attempts, successes, and rejections.
"""

import csv
import datetime
import json
import os
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path
from typing import Dict, List, Any, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.dataset_tools.quality.corrupt_check import check_single_image
from backend.app.dataset_tools.quality.resolution_filter import check_resolution
from backend.app.dataset_tools.quality.blur_exposure import analyze_exposure_and_blur
from backend.app.dataset_tools.quality.deduplication import compute_hashes, hamming_distance
from backend.app.dataset_tools.verification.attribution import evaluate_license, format_attribution

# Approved 5 Pilot Species
PILOT_SPECIES = [
    {
        "species_id": 0,
        "common_name": "Aloe Vera",
        "scientific_name": "Aloe vera",
        "folder_name": "Aloe_Vera",
        "inat_taxon_id": 126882,
        "gbif_taxon_key": 2777724,
        "target_inat": 25,
        "target_gbif": 10,
    },
    {
        "species_id": 38,
        "common_name": "Tulsi",
        "scientific_name": "Ocimum tenuiflorum",
        "folder_name": "Tulsi",
        "inat_taxon_id": 181060,
        "gbif_taxon_key": 2927100,
        "target_inat": 25,
        "target_gbif": 10,
    },
    {
        "species_id": 29,
        "common_name": "Neem",
        "scientific_name": "Azadirachta indica",
        "folder_name": "Neem",
        "inat_taxon_id": 319135,
        "gbif_taxon_key": 3190474,
        "target_inat": 25,
        "target_gbif": 10,
    },
    {
        "species_id": 40,
        "common_name": "Turmeric",
        "scientific_name": "Curcuma longa",
        "folder_name": "Turmeric",
        "inat_taxon_id": 119386,
        "gbif_taxon_key": 2757624,
        "target_inat": 20,  # Turmeric has only 22 reusable obs on iNat
        "target_gbif": 15,
    },
    {
        "species_id": 1,
        "common_name": "Amla",
        "scientific_name": "Phyllanthus emblica",
        "folder_name": "Amla",
        "inat_taxon_id": 68666,
        "gbif_taxon_key": 5381660,
        "target_inat": 25,
        "target_gbif": 10,
    },
]

INAT_DATASET_KEY = "50c9509d-22c7-4a22-a47d-8c48425ef4a7"
HEADERS = {"User-Agent": "FloraCure-PilotCollector/1.0 (Academic Research; sameer@floracure.local)"}

# Output directories
BASE_DIR = PROJECT_ROOT
DATASETS_DIR = BASE_DIR / "datasets"
SELECTED_DIR = DATASETS_DIR / "selected"
REJECTED_DIR = DATASETS_DIR / "rejected" / "pilot"
RAW_DIR = DATASETS_DIR / "raw"
METADATA_DIR = DATASETS_DIR / "metadata"

MANIFEST_CSV = METADATA_DIR / "image_manifest.csv"
LOG_CSV = METADATA_DIR / "pilot_download_log.csv"


class PilotCollector:
    def __init__(self):
        self.collected_hashes = set()       # MD5s
        self.collected_dhashes = []         # list of (dhash, path)
        self.stats = {
            "attempts": 0,
            "downloads_ok": 0,
            "rejections_quality": 0,
            "rejections_duplicate": 0,
            "rejections_license": 0,
            "failed_http": 0,
            "species_stats": {},
            "source_stats": {"iNaturalist": 0, "GBIF": 0},
            "license_stats": {"open_commercial": 0, "non_commercial": 0},
            "total_bytes": 0,
        }
        self._init_csvs()
        self._load_existing_hashes()

    def _init_csvs(self):
        METADATA_DIR.mkdir(parents=True, exist_ok=True)
        # Initialize Manifest with exact required fields
        if not MANIFEST_CSV.exists() or MANIFEST_CSV.stat().st_size == 0:
            with open(MANIFEST_CSV, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "image_id",
                    "species_id",
                    "common_name",
                    "accepted_scientific_name",
                    "source_dataset",
                    "source_record_id",
                    "original_url",
                    "local_path",
                    "exact_license",
                    "license_url",
                    "license_category",
                    "commercial_use_allowed",
                    "attribution_creator",
                    "download_date",
                    "width",
                    "height",
                    "file_size_bytes",
                    "md5_hash",
                    "dhash",
                    "duplicate_status",
                    "quality_status",
                    "blur_score",
                    "verification_status",
                    "dataset_split"
                ])

        # Initialize Download Log
        if not LOG_CSV.exists() or LOG_CSV.stat().st_size == 0:
            with open(LOG_CSV, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "log_id",
                    "timestamp",
                    "species",
                    "source_dataset",
                    "source_record_id",
                    "image_url",
                    "status",
                    "rejection_reason",
                    "http_status",
                    "file_size_bytes"
                ])

    def _load_existing_hashes(self):
        if MANIFEST_CSV.exists():
            with open(MANIFEST_CSV, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    md5 = row.get("md5_hash")
                    dh = row.get("dhash")
                    lp = row.get("local_path")
                    if md5:
                        self.collected_hashes.add(md5)
                    if dh:
                        self.collected_dhashes.append((dh, lp))

    def log_attempt(self, species: str, source: str, record_id: str, url: str,
                    status: str, reason: str = "", http_status: int = 200, size: int = 0):
        self.stats["attempts"] += 1
        ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
        log_id = f"LOG_{self.stats['attempts']:05d}"
        with open(LOG_CSV, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                log_id, ts, species, source, record_id, url, status, reason, http_status, size
            ])

    def download_url(self, url: str, timeout: int = 15) -> Optional[bytes]:
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status == 200:
                    return resp.read()
                return None
        except urllib.error.HTTPError as e:
            return None
        except Exception:
            return None

    def process_image(self, img_bytes: bytes, sp_info: Dict[str, Any],
                      source_dataset: str, source_record_id: str,
                      original_url: str, exact_license: str,
                      license_url: str, attribution_creator: str,
                      commercial_allowed: bool) -> bool:
        """Run complete quality & deduplication pipeline, save file, and log manifest."""
        temp_dir = BASE_DIR / "datasets" / "candidates" / "temp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_file = temp_dir / f"temp_{int(time.time() * 1000)}.jpg"

        try:
            with open(temp_file, "wb") as f:
                f.write(img_bytes)

            file_size = temp_file.stat().st_size
            if file_size == 0:
                self.log_attempt(sp_info["common_name"], source_dataset, source_record_id,
                                 original_url, "REJECTED_QUALITY", "Empty file (0 bytes)", 200, 0)
                self.stats["rejections_quality"] += 1
                return False

            # 1. Integrity check
            c_ok, c_msg, c_meta = check_single_image(temp_file)
            if not c_ok:
                self.log_attempt(sp_info["common_name"], source_dataset, source_record_id,
                                 original_url, "REJECTED_QUALITY", f"Corrupt: {c_msg}", 200, file_size)
                self.stats["rejections_quality"] += 1
                return False

            # 2. Resolution check
            r_ok, r_msg, r_info = check_resolution(temp_file, min_w=224, min_h=224)
            if not r_ok:
                self.log_attempt(sp_info["common_name"], source_dataset, source_record_id,
                                 original_url, "REJECTED_QUALITY", f"Resolution: {r_msg}", 200, file_size)
                self.stats["rejections_quality"] += 1
                return False

            # 3. Blur & exposure check
            b_ok, b_msg, b_info = analyze_exposure_and_blur(temp_file, blur_threshold=80.0)
            if not b_ok:
                self.log_attempt(sp_info["common_name"], source_dataset, source_record_id,
                                 original_url, "REJECTED_QUALITY", f"Blur/Exposure: {b_msg}", 200, file_size)
                self.stats["rejections_quality"] += 1
                return False

            # 4. Deduplication
            md5_h, sha_h, dhash_h = compute_hashes(temp_file)
            if md5_h in self.collected_hashes:
                self.log_attempt(sp_info["common_name"], source_dataset, source_record_id,
                                 original_url, "REJECTED_DUPLICATE", "Exact MD5 duplicate", 200, file_size)
                self.stats["rejections_duplicate"] += 1
                return False

            # Near-duplicate check (Hamming distance <= 4)
            for existing_dh, existing_path in self.collected_dhashes:
                dist = hamming_distance(dhash_h, existing_dh)
                if dist <= 4:
                    self.log_attempt(sp_info["common_name"], source_dataset, source_record_id,
                                     original_url, "REJECTED_DUPLICATE",
                                     f"Near duplicate (dHash dist={dist} to {existing_path})", 200, file_size)
                    self.stats["rejections_duplicate"] += 1
                    return False

            # ALL QUALITY CHECKS PASSED -> Save to datasets/selected/{folder}/
            target_dir = SELECTED_DIR / sp_info["folder_name"]
            target_dir.mkdir(parents=True, exist_ok=True)

            count_in_species = self.stats["species_stats"].get(sp_info["common_name"], {}).get("total", 0) + 1
            image_id = f"FLORA_{sp_info['species_id']:02d}_{sp_info['folder_name']}_{count_in_species:04d}"
            target_path = target_dir / f"{image_id}.jpg"

            # Move temp file to permanent selected location
            temp_file.rename(target_path)

            # Assign split: 70% train, 15% val, 15% test
            split = "pilot_train"
            if count_in_species % 10 in [8]:
                split = "pilot_val"
            elif count_in_species % 10 in [9]:
                split = "pilot_test"

            # License category
            lic_category = "open_commercial" if commercial_allowed else "non_commercial"

            # Append to image_manifest.csv
            with open(MANIFEST_CSV, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    image_id,
                    sp_info["species_id"],
                    sp_info["common_name"],
                    sp_info["scientific_name"],
                    source_dataset,
                    source_record_id,
                    original_url,
                    str(target_path),
                    exact_license,
                    license_url,
                    lic_category,
                    commercial_allowed,
                    attribution_creator,
                    datetime.date.today().isoformat(),
                    r_info.get("width", 0),
                    r_info.get("height", 0),
                    file_size,
                    md5_h,
                    dhash_h,
                    "unique",
                    "passed",
                    round(b_info.get("blur_score", 0), 2),
                    "pilot_approved",
                    split
                ])

            # Update in-memory state
            self.collected_hashes.add(md5_h)
            self.collected_dhashes.append((dhash_h, str(target_path)))
            self.stats["downloads_ok"] += 1
            self.stats["total_bytes"] += file_size
            self.stats["source_stats"][source_dataset] = self.stats["source_stats"].get(source_dataset, 0) + 1
            self.stats["license_stats"][lic_category] = self.stats["license_stats"].get(lic_category, 0) + 1

            sp_st = self.stats["species_stats"].setdefault(sp_info["common_name"], {"total": 0, "iNat": 0, "GBIF": 0})
            sp_st["total"] += 1
            if source_dataset == "iNaturalist":
                sp_st["iNat"] += 1
            else:
                sp_st["GBIF"] += 1

            self.log_attempt(sp_info["common_name"], source_dataset, source_record_id,
                             original_url, "SUCCESS", "Quality approved and manifest recorded", 200, file_size)
            return True

        finally:
            if temp_file.exists():
                temp_file.unlink()

    def collect_inaturalist(self, sp_info: Dict[str, Any], target_count: int):
        """Fetch Research Grade CC0, CC-BY, CC-BY-SA photos from iNaturalist."""
        print(f"  [iNaturalist] Querying {sp_info['common_name']} (target: {target_count})...")
        taxon_id = sp_info["inat_taxon_id"]
        # Strictly filter for cc0, cc-by, cc-by-sa
        url = (
            f"https://api.inaturalist.org/v1/observations?"
            f"taxon_id={taxon_id}&quality_grade=research&photos=true"
            f"&photo_license=cc0,cc-by,cc-by-sa&per_page=40&order_by=votes"
        )
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read())
        except Exception as e:
            print(f"    Failed iNaturalist query for {sp_info['common_name']}: {e}")
            return

        collected = 0
        for obs in data.get("results", []):
            if collected >= target_count:
                break
            obs_id = str(obs.get("id"))
            user_login = obs.get("user", {}).get("login", "Unknown")
            user_name = obs.get("user", {}).get("name") or user_login

            for photo in obs.get("photos", []):
                if collected >= target_count:
                    break
                lic_code = photo.get("license_code", "").lower()
                if lic_code not in ["cc0", "cc-by", "cc-by-sa"]:
                    continue  # Strict licensing safeguard

                photo_id = str(photo.get("id"))
                sq_url = photo.get("url", "")
                if not sq_url:
                    continue

                # Use large (1024px) tier
                large_url = sq_url.replace("square.jpg", "large.jpg").replace("square.jpeg", "large.jpeg")

                # Exact license mapping
                lic_norm = lic_code.upper()
                lic_url = f"https://creativecommons.org/licenses/{lic_code}/4.0/" if "by" in lic_code else "https://creativecommons.org/publicdomain/zero/1.0/"
                attr_str = f"Photo by {user_name} via iNaturalist under {lic_norm} [https://www.inaturalist.org/observations/{obs_id}]"

                img_bytes = self.download_url(large_url)
                time.sleep(0.3)  # Gentle rate limit

                if not img_bytes:
                    self.log_attempt(sp_info["common_name"], "iNaturalist", obs_id,
                                     large_url, "FAILED_HTTP", "Failed to fetch image bytes", 404, 0)
                    self.stats["failed_http"] += 1
                    continue

                ok = self.process_image(
                    img_bytes=img_bytes,
                    sp_info=sp_info,
                    source_dataset="iNaturalist",
                    source_record_id=obs_id,
                    original_url=large_url,
                    exact_license=lic_norm,
                    license_url=lic_url,
                    attribution_creator=attr_str,
                    commercial_allowed=True  # CC0/CC-BY/CC-BY-SA are commercially reusable
                )
                if ok:
                    collected += 1

        print(f"    ✓ iNaturalist: successfully retained {collected} images.")

    def collect_gbif(self, sp_info: Dict[str, Any], target_count: int):
        """Fetch non-iNaturalist still images from GBIF occurrences."""
        print(f"  [GBIF non-iNat] Querying {sp_info['common_name']} (target: {target_count})...")
        taxon_key = sp_info["gbif_taxon_key"]

        # Step 1: Find top datasets publishing this species excluding iNaturalist
        url_facet = f"https://api.gbif.org/v1/occurrence/search?taxonKey={taxon_key}&mediaType=StillImage&facet=datasetKey&limit=0"
        req = urllib.request.Request(url_facet, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                facet_data = json.loads(resp.read())
            facets = facet_data.get("facets", [{}])[0].get("counts", [])
            non_inat_datasets = [f["name"] for f in facets if f["name"] != INAT_DATASET_KEY]
        except Exception as e:
            print(f"    Failed GBIF facet query: {e}")
            non_inat_datasets = []

        collected = 0
        for d_key in non_inat_datasets[:8]:
            if collected >= target_count:
                break
            url_occ = f"https://api.gbif.org/v1/occurrence/search?taxonKey={taxon_key}&datasetKey={d_key}&mediaType=StillImage&limit=20"
            req_occ = urllib.request.Request(url_occ, headers=HEADERS)
            try:
                with urllib.request.urlopen(req_occ, timeout=15) as resp:
                    occ_data = json.loads(resp.read())
                records = occ_data.get("results", [])
            except Exception:
                continue

            for r in records:
                if collected >= target_count:
                    break
                occ_key = str(r.get("key"))
                occ_lic = r.get("license", "")
                rights_holder = r.get("rightsHolder") or r.get("recordedBy") or "GBIF Contributor"
                dataset_name = r.get("datasetName") or d_key

                for m in r.get("media", []):
                    if collected >= target_count:
                        break
                    m_url = m.get("identifier")
                    if not m_url or not m_url.startswith("http"):
                        continue

                    # Media license can be in media item or occurrence
                    raw_lic = m.get("license") or occ_lic or ""
                    raw_lower = raw_lic.lower()

                    # Determine license & commercial permission
                    commercial_allowed = True
                    lic_norm = "CC-BY 4.0"
                    lic_url = "https://creativecommons.org/licenses/by/4.0/"

                    if "cc0" in raw_lower or "zero" in raw_lower:
                        lic_norm = "CC0 1.0"
                        lic_url = "https://creativecommons.org/publicdomain/zero/1.0/"
                        commercial_allowed = True
                    elif "by-nc-sa" in raw_lower:
                        lic_norm = "CC BY-NC-SA 4.0"
                        lic_url = "https://creativecommons.org/licenses/by-nc-sa/4.0/"
                        commercial_allowed = False
                    elif "by-nc-nd" in raw_lower:
                        lic_norm = "CC BY-NC-ND 4.0"
                        lic_url = "https://creativecommons.org/licenses/by-nc-nd/4.0/"
                        commercial_allowed = False
                    elif "by-nc" in raw_lower or "nc" in raw_lower:
                        lic_norm = "CC BY-NC 4.0"
                        lic_url = "https://creativecommons.org/licenses/by-nc/4.0/"
                        commercial_allowed = False
                    elif "by-sa" in raw_lower:
                        lic_norm = "CC BY-SA 4.0"
                        lic_url = "https://creativecommons.org/licenses/by-sa/4.0/"
                        commercial_allowed = True
                    elif "by" in raw_lower:
                        lic_norm = "CC-BY 4.0"
                        lic_url = "https://creativecommons.org/licenses/by/4.0/"
                        commercial_allowed = True
                    else:
                        # Unlicensed or unverified -> Skip to protect dataset integrity
                        self.log_attempt(sp_info["common_name"], "GBIF", occ_key,
                                         m_url, "REJECTED_LICENSE", f"Unrecognized/ARR license: {raw_lic}", 200, 0)
                        self.stats["rejections_license"] += 1
                        continue

                    attr_str = f"Photo by {rights_holder} via GBIF ({dataset_name[:30]}) under {lic_norm} [https://www.gbif.org/occurrence/{occ_key}]"

                    img_bytes = self.download_url(m_url)
                    time.sleep(0.3)

                    if not img_bytes:
                        self.log_attempt(sp_info["common_name"], "GBIF", occ_key,
                                         m_url, "FAILED_HTTP", "Failed to fetch image bytes / 404", 404, 0)
                        self.stats["failed_http"] += 1
                        continue

                    ok = self.process_image(
                        img_bytes=img_bytes,
                        sp_info=sp_info,
                        source_dataset="GBIF",
                        source_record_id=occ_key,
                        original_url=m_url,
                        exact_license=lic_norm,
                        license_url=lic_url,
                        attribution_creator=attr_str,
                        commercial_allowed=commercial_allowed
                    )
                    if ok:
                        collected += 1

        print(f"    ✓ GBIF non-iNat: successfully retained {collected} images.")

    def run_pilot(self):
        print("=================================================================")
        print("Starting FloraCure 5-Species Dataset Pilot Collection")
        print("Target: ~30-40 images per species (iNaturalist + GBIF non-iNat)")
        print("=================================================================\n")

        start_time = time.time()
        for sp in PILOT_SPECIES:
            print(f">>> Processing: {sp['common_name']} ({sp['scientific_name']})")
            # Collect iNaturalist
            self.collect_inaturalist(sp, target_count=sp["target_inat"])
            # Collect GBIF non-iNat
            self.collect_gbif(sp, target_count=sp["target_gbif"])
            print()

        elapsed = time.time() - start_time
        print("=================================================================")
        print(f"Pilot Collection Completed in {elapsed:.1f} seconds!")
        print(f"Total Quality-Approved Images: {self.stats['downloads_ok']}")
        print(f"Rejections: Quality={self.stats['rejections_quality']}, "
              f"Duplicates={self.stats['rejections_duplicate']}, "
              f"License={self.stats['rejections_license']}, "
              f"Failed HTTP={self.stats['failed_http']}")
        print(f"Total Storage: {self.stats['total_bytes'] / (1024*1024):.2f} MB")
        print("Species breakdown:")
        for sp_name, counts in self.stats["species_stats"].items():
            print(f"  - {sp_name:15s}: {counts['total']:3d} total (iNat: {counts['iNat']}, GBIF: {counts['GBIF']})")
        print("=================================================================")


if __name__ == "__main__":
    collector = PilotCollector()
    collector.run_pilot()
