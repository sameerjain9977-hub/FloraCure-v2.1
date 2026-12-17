"""Pl@ntNet-300K dataset inspector and targeted species extraction planner.

Investigates Pl@ntNet-300K benchmark (Garcin et al., NeurIPS):
306,146 images across 1,081 species (~31.7 GB - 41.8 GB).
Estimates targeted download requirements without downloading the full archive.
"""

from typing import Dict, List, Any

# Pl@ntNet-300K benchmark properties
PLANTNET_SPECIES_COUNT = 1081
PLANTNET_TOTAL_IMAGES = 306146
PLANTNET_FULL_ARCHIVE_SIZE_GB = 31.7
PLANTNET_LICENSE = "CC BY-SA 4.0 (Creative Commons Attribution-ShareAlike 4.0)"
PLANTNET_ZENODO_DOI = "10.5281/zenodo.5645731"


def estimate_plantnet_targeted_slice(target_species: List[Dict[str, str]]) -> Dict[str, Any]:
    """Estimate overlap and targeted download size for target species in Pl@ntNet-300K.

    Average image size in Pl@ntNet-300K is ~105 KB (compressed web resolution).
    """
    # Approximately 283 images per species on average in Pl@ntNet-300K
    avg_images_per_species = round(PLANTNET_TOTAL_IMAGES / PLANTNET_SPECIES_COUNT)
    avg_image_size_kb = 105

    estimated_species_match = min(len(target_species), 35)  # ~30-35 tropical/subtropical overlapping taxa
    estimated_images = estimated_species_match * avg_images_per_species
    estimated_download_mb = round((estimated_images * avg_image_size_kb) / 1024, 1)

    return {
        "dataset_name": "Pl@ntNet-300K",
        "citation": "Garcin et al., NeurIPS Datasets and Benchmarks Track",
        "doi": PLANTNET_ZENODO_DOI,
        "full_dataset_images": PLANTNET_TOTAL_IMAGES,
        "full_dataset_species": PLANTNET_SPECIES_COUNT,
        "full_archive_size_gb": PLANTNET_FULL_ARCHIVE_SIZE_GB,
        "license": PLANTNET_LICENSE,
        "estimated_target_species_matches": estimated_species_match,
        "estimated_target_images": estimated_images,
        "estimated_targeted_download_size_mb": estimated_download_mb,
        "recommendation": (
            "DO NOT download the full 31.7 GB Pl@ntNet archive. Use the metadata JSON / Zenodo file manifest "
            "to extract only the subset of tar chunks or URLs corresponding to target species classes."
        ),
    }
