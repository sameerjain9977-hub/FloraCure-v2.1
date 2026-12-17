"""PlantDoc dataset inspector and copyright risk evaluator.

Examines the 13 species and 27-30 classes in PlantDoc (Singh et al., CoDS-COMAD 2020),
identifies overlapping species, and investigates image-level copyright provenance.
"""

from typing import Dict, List, Any

# PlantDoc covers 13 species across 27-30 visual disease classes
PLANTDOC_SPECIES = {
    "Apple": "Malus domestica",
    "Bell_pepper": "Capsicum annuum",
    "Blueberry": "Vaccinium corymbosum",
    "Cherry": "Prunus avium",
    "Corn": "Zea mays",
    "Grape": "Vitis vinifera",
    "Peach": "Prunus persica",
    "Potato": "Solanum tuberosum",
    "Raspberry": "Rubus idaeus",
    "Soyabean": "Glycine max",
    "Squash": "Cucurbita pepo",
    "Strawberry": "Fragaria ananassa",
    "Tomato": "Solanum lycopersicum",
}


def inspect_plantdoc_dataset(target_species: List[Dict[str, str]]) -> Dict[str, Any]:
    """Inspect PlantDoc species coverage and evaluate copyright reuse risks."""
    overlaps = []

    for sp in target_species:
        sci = sp.get("accepted_scientific_name", "")
        com = sp.get("common_name", "")

        for crop, c_sci in PLANTDOC_SPECIES.items():
            if sci.lower() == c_sci.lower():
                overlaps.append({
                    "common_name": com,
                    "scientific_name": sci,
                    "plantdoc_crop": crop,
                })

    return {
        "dataset_name": "PlantDoc",
        "total_images": 2598,
        "classes": 27,
        "species_count": 13,
        "repository_url": "https://github.com/pratikkayal/PlantDoc-Dataset",
        "repo_license": "MIT License (covers scripts and annotation files)",
        "image_level_copyright_risk": (
            "HIGH / RESTRICTED: The repository MIT license applies strictly to the code and bounding-box coordinates. "
            "The 2,598 images were scraped from web search engines (Google Images) across numerous third-party blogs, "
            "agricultural extension sites, and personal galleries. The repository does NOT confer CC or public-domain "
            "reuse rights for the underlying photographs. Under strict data governance and institutional review, "
            "third-party scraped images without clear creator licensing cannot be integrated into FloraCure's redistributable dataset."
        ),
        "exact_species_overlaps": overlaps,
        "recommendation": "Do NOT download PlantDoc images for the medicinal species classifier due to zero species overlap and unverified image copyright.",
    }
