"""Orchestrator script for FloraCure multi-source dataset metadata and reporting.

Compiles:
- datasets/metadata/species_registry.csv
- datasets/metadata/image_manifest.csv
- datasets/metadata/source_licences.csv
- datasets/metadata/source_comparison.csv
- datasets/metadata/download_report.csv
"""

import csv
import json
import sys
from pathlib import Path
from typing import List, Dict, Any

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.dataset_tools.sources.simpd import SIMPD_CATALOGUE, inspect_simpd_overlap
from backend.app.dataset_tools.sources.cimpd import CIMPD_CATALOGUE, inspect_cimpd_overlap
from backend.app.dataset_tools.sources.plantvillage import inspect_plantvillage_overlap
from backend.app.dataset_tools.sources.plantdoc import inspect_plantdoc_dataset
from backend.app.dataset_tools.sources.plantnet import estimate_plantnet_targeted_slice


def generate_all_metadata_reports(
    resolved_species: List[Dict[str, Any]], output_dir: Path
):
    """Generate all 5 metadata CSV reports required for the dataset collection system."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. species_registry.csv
    registry_file = output_dir / "species_registry.csv"
    with open(registry_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "common_name",
            "accepted_scientific_name",
            "synonyms",
            "gbif_taxon_key",
            "inaturalist_taxon_id",
            "dataset_class_matches",
            "verification_status",
            "gbif_status",
            "notes"
        ])
        for sp in resolved_species:
            notes = ""
            if sp.get("verification_status") == "proposed_addition":
                notes = "Proposed addition from regional medicinal flora; pending final user signoff."
            writer.writerow([
                sp.get("common_name"),
                sp.get("accepted_scientific_name"),
                sp.get("synonyms", ""),
                sp.get("gbif_taxon_key", ""),
                sp.get("inaturalist_taxon_id", ""),
                sp.get("dataset_class_matches", ""),
                sp.get("verification_status", "canonical_dimpsar"),
                sp.get("gbif_status", ""),
                notes
            ])
    print(f"  ✓ Written: {registry_file} ({len(resolved_species)} species)")

    # 2. image_manifest.csv (Master Schema Template)
    manifest_file = output_dir / "image_manifest.csv"
    with open(manifest_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "image_id",
            "species_common",
            "accepted_scientific_name",
            "source_dataset",
            "source_record_id",
            "source_url",
            "photographer",
            "license",
            "license_category",
            "attribution",
            "local_path",
            "md5_hash",
            "dhash",
            "width",
            "height",
            "blur_score",
            "quality_status",
            "botanical_review_status",
            "reviewer_notes"
        ])
    print(f"  ✓ Written: {manifest_file} (Schema initialized)")

    # 3. source_licences.csv
    licences_file = output_dir / "source_licences.csv"
    with open(licences_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "source_dataset",
            "access_type",
            "applicable_licenses",
            "commercial_use_permitted",
            "attribution_required",
            "download_rate_limit",
            "legal_and_compliance_notes"
        ])
        writer.writerow([
            "iNaturalist",
            "Open REST API (OAuth optional)",
            "Per-image (CC0, CC BY, CC BY-NC, CC BY-SA, ARR)",
            "Only for CC0 / CC-BY / CC-BY-SA",
            "Yes (Photo by {user} under {license} on iNaturalist)",
            "Max 1 request/second; bulk via AWS Open Data Registry",
            "Must filter by license code; omit All Rights Reserved (ARR) images."
        ])
        writer.writerow([
            "GBIF",
            "Open REST API & Darwin Core Archive (DwC-A)",
            "Dataset & Media level (CC0, CC BY, CC BY-NC)",
            "Depends on occurrence media license",
            "Yes (GBIF occurrence DOI & rightsHolder credit)",
            "API limit 20 req/s; Async download requests for bulk DwC-A",
            "Images hosted externally; download requests generate citable DOI."
        ])
        writer.writerow([
            "SIMPD (Mendeley Data)",
            "Open Data Repository Download",
            "CC BY-NC 3.0 Unported",
            "NO (Non-Commercial / Educational Only; Commercial Prohibited)",
            "Yes (Mendeley Data / Data in Brief citation to Gopu et al.)",
            "Direct ZIP / Hugging Face mirror",
            "Mendeley Data DOI: 10.17632/9d89vjcghv.2. Non-commercial restriction applies."
        ])
        writer.writerow([
            "CIMPD (Mendeley / Data in Brief)",
            "Open Data Repository Download",
            "CC BY 4.0 International",
            "Yes (with attribution to Singh, Tomar, Tiwari et al., 2025)",
            "Yes (Data in Brief citation)",
            "Direct repository download",
            "Controlled laboratory setup (excised leaves on white paper background under uniform artificial lighting). Provides healthy and diseased leaf labels."
        ])
        writer.writerow([
            "PlantVillage (Hugging Face)",
            "Public Benchmark Download",
            "CC0 1.0 Universal",
            "Yes",
            "Not legally required, but academically cited",
            "Hugging Face hub download",
            "Zero botanical overlap with FloraCure's 60 medicinal target species."
        ])
        writer.writerow([
            "PlantDoc (GitHub)",
            "Open Source Code Repository",
            "MIT for code/annotations; Images scraped without license",
            "NO (high legal/copyright risk)",
            "Unclear / scattered third-party rights",
            "Git clone",
            "HIGH RISK: Scraped from Google Images. Do NOT use for redistributable dataset."
        ])
        writer.writerow([
            "Pl@ntNet-300K (Zenodo)",
            "Research Benchmark Archive",
            "CC BY-SA 4.0",
            "Yes (under ShareAlike terms)",
            "Yes (Garcin et al., NeurIPS citation)",
            "Zenodo tar chunks / Zenodo API",
            "Large archive (31.7 GB). Download only targeted species slices."
        ])
    print(f"  ✓ Written: {licences_file}")

    # 4. source_comparison.csv
    simpd_info = inspect_simpd_overlap(resolved_species)
    cimpd_info = inspect_cimpd_overlap(resolved_species)
    pv_info = inspect_plantvillage_overlap(resolved_species)
    pdoc_info = inspect_plantdoc_dataset(resolved_species)
    pnet_info = estimate_plantnet_targeted_slice(resolved_species)

    comparison_file = output_dir / "source_comparison.csv"
    with open(comparison_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "source_dataset",
            "total_images_in_source",
            "total_classes_in_source",
            "target_species_matches",
            "estimated_relevant_images",
            "license_type",
            "download_size_estimate",
            "suitability_ranking",
            "key_recommendation"
        ])
        writer.writerow([
            "iNaturalist",
            "> 50,000,000 observations",
            "> 30,000 plant taxa",
            "60 / 60 (100% coverage)",
            "> 500,000 research-grade photos",
            "Per-image CC licenses",
            "On-demand (approx 50 MB / species for 100 photos)",
            "Tier 1 (Highest)",
            "Primary source: authentic field photos, Research Grade, CC-BY/CC0 filtered."
        ])
        writer.writerow([
            "GBIF",
            "> 100,000,000 occurrences",
            "> 50,000 plant taxa",
            "60 / 60 (100% coverage)",
            "> 800,000 media records",
            "CC0 / CC-BY / CC-BY-NC",
            "Combined DwC-A metadata (~15 MB) + images",
            "Tier 1 (Highest)",
            "Primary biodiversity registry: Darwin Core metadata, taxonomic authority."
        ])
        writer.writerow([
            "SIMPD",
            "2,513 images",
            "20 species",
            f"{simpd_info['matched_target_species_count']} / 60",
            simpd_info["total_matched_images"],
            "CC BY-NC 3.0",
            "~ 1.8 GB",
            "Tier 2 (Non-Commercial Regional)",
            "Authentic South Indian medicinal flora. Restricted to non-commercial / research use."
        ])
        writer.writerow([
            "CIMPD",
            "9,130 images",
            "23 species",
            f"{cimpd_info['matched_target_species_count']} / 60",
            cimpd_info["total_matched_images"],
            "CC BY 4.0",
            "~ 1.2 GB",
            "Tier 2 (Controlled Leaf Pathology)",
            "Central Indian leaf dataset. NOTE: Controlled white-background setup (not field diversity). Healthy/diseased leaf labels."
        ])
        writer.writerow([
            "Pl@ntNet-300K",
            "306,146 images",
            "1,081 species",
            "~ 32-35 species",
            "~ 9,000 images",
            "CC BY-SA 4.0",
            "31.7 GB full (Targeted slice: ~ 900 MB)",
            "Tier 3 (Selective Secondary)",
            "Extract targeted species slices only; do not download entire archive."
        ])
        writer.writerow([
            "PlantVillage",
            "54,306 images",
            "38 classes (14 crops)",
            "0 / 60 (Zero overlap with medicinal list)",
            "0",
            "CC0",
            "1.0 GB",
            "Tier 4 (Not Recommended)",
            "Agricultural crop pathology only. No species overlap with 60 target plants."
        ])
        writer.writerow([
            "PlantDoc",
            "2,598 images",
            "27 classes (13 crops)",
            "0 / 60 (Zero overlap with medicinal list)",
            "0",
            "Unverified / Third-party web scrapes",
            "380 MB",
            "Tier 5 (Reject)",
            "Zero overlap + severe third-party image copyright ambiguity."
        ])
    print(f"  ✓ Written: {comparison_file}")

    # 5. download_report.csv (Species-by-species inventory and readiness)
    simpd_map = {item["scientific_name"].lower(): item["images"] for item in SIMPD_CATALOGUE}
    cimpd_map = {item["scientific_name"].lower(): item["healthy"] + item["unhealthy"] for item in CIMPD_CATALOGUE}

    download_report_file = output_dir / "download_report.csv"
    with open(download_report_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "species_index",
            "common_name",
            "accepted_scientific_name",
            "verification_status",
            "inat_research_grade_available",
            "gbif_still_images_available",
            "simpd_images_available",
            "cimpd_images_available",
            "recommended_target_sample_size",
            "recommended_primary_source",
            "data_collection_readiness"
        ])
        for idx, sp in enumerate(resolved_species, 1):
            sci_lower = sp["accepted_scientific_name"].lower()
            inat_count = sp.get("inat_observations", 0)
            gbif_count = sp.get("gbif_still_images", 0)
            simpd_count = simpd_map.get(sci_lower, 0)
            cimpd_count = cimpd_map.get(sci_lower, 0)

            # Determine best primary source
            primary_source = "iNaturalist (CC-BY/CC0)"
            if cimpd_count > 0 and simpd_count > 0:
                primary_source = "CIMPD + SIMPD + iNaturalist"
            elif cimpd_count > 0:
                primary_source = "CIMPD + iNaturalist"
            elif simpd_count > 0:
                primary_source = "SIMPD + iNaturalist"

            readiness = "READY FOR COLLECTION"
            if inat_count < 50 and gbif_count < 50 and simpd_count == 0 and cimpd_count == 0:
                readiness = "DATA GAP - SPARSE SOURCE"

            writer.writerow([
                idx,
                sp["common_name"],
                sp["accepted_scientific_name"],
                sp.get("verification_status", ""),
                inat_count,
                gbif_count,
                simpd_count,
                cimpd_count,
                150,  # Balanced target per class
                primary_source,
                readiness
            ])
    print(f"  ✓ Written: {download_report_file}")


if __name__ == "__main__":
    cache_path = PROJECT_ROOT / "datasets/metadata/resolved_species_cache.json"
    if not cache_path.exists():
        cache_path = PROJECT_ROOT / "resolved_species_cache.json"
    if not cache_path.exists():
        print("Error: resolved_species_cache.json not found!")
        exit(1)

    with open(cache_path, "r", encoding="utf-8") as f:
        resolved_species = json.load(f)

    print(f"Loaded {len(resolved_species)} resolved species from cache.")
    output_directory = PROJECT_ROOT / "datasets/metadata"
    generate_all_metadata_reports(resolved_species, output_directory)
    print("All 5 metadata CSV reports generated successfully!")

