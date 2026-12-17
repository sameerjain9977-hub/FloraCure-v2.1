"""South Indian Medicinal Plants Dataset (SIMPD) metadata inspector.

Investigates Mendeley Data SIMPD V1 / V2 (Arunachalam et al., Data in Brief 2025):
2,513 natural unconstrained images across 20 South Indian medicinal plant species.
"""

from typing import Dict, List, Any

# SIMPD 20 Canonical Species from Mendeley Data V2 (DOI: 10.17632/9d89vjcghv.2)
SIMPD_CATALOGUE = [
    {"scientific_name": "Abutilon indicum", "common_name": "Thuthi / Indian Mallow", "images": 165},
    {"scientific_name": "Aloe vera", "common_name": "Aloe Vera (syn. A. barbadensis)", "images": 145},
    {"scientific_name": "Calotropis gigantea", "common_name": "Ekka / Crown Flower", "images": 106},
    {"scientific_name": "Canna indica", "common_name": "Canna / Indian Shot", "images": 149},
    {"scientific_name": "Cissus quadrangularis", "common_name": "Pirandai / Veldt Grape", "images": 134},
    {"scientific_name": "Curcuma longa", "common_name": "Turmeric / Haldi", "images": 110},
    {"scientific_name": "Eclipta prostrata", "common_name": "Bhringraj / False Daisy", "images": 208},
    {"scientific_name": "Eichhornia crassipes", "common_name": "Water Hyacinth", "images": 202},
    {"scientific_name": "Hibiscus rosa-sinensis", "common_name": "Hibiscus", "images": 113},
    {"scientific_name": "Ixora coccinea", "common_name": "Ixora / Jungle Geranium", "images": 114},
    {"scientific_name": "Justicia adhatoda", "common_name": "Vasaka / Malabar Nut", "images": 100},
    {"scientific_name": "Murraya koenigii", "common_name": "Curry Leaf", "images": 118},
    {"scientific_name": "Ocimum tenuiflorum", "common_name": "Tulsi (syn. O. sanctum)", "images": 102},
    {"scientific_name": "Aerva lanata", "common_name": "Sirupeelai / Mountain Knotgrass", "images": 119},
    {"scientific_name": "Phyllanthus amarus", "common_name": "Keezhanelli / Bhumi Amla", "images": 111},
    {"scientific_name": "Ricinus communis", "common_name": "Castor", "images": 109},
    {"scientific_name": "Senna auriculata", "common_name": "Avaram / Tanner's Cassia", "images": 125},
    {"scientific_name": "Sesbania grandiflora", "common_name": "Agathi / Hummingbird Tree", "images": 91},
    {"scientific_name": "Trifolium repens", "common_name": "White Clover", "images": 100},
    {"scientific_name": "Ziziphus mauritiana", "common_name": "Ber / Indian Jujube", "images": 92},
]


def inspect_simpd_overlap(target_species: List[Dict[str, str]]) -> Dict[str, Any]:
    """Compare SIMPD species with FloraCure target list."""
    matched = []
    total_images_available = 0

    target_map = {sp["accepted_scientific_name"].lower(): sp for sp in target_species}

    for item in SIMPD_CATALOGUE:
        sci = item["scientific_name"].lower()
        if sci in target_map:
            t_sp = target_map[sci]
            matched.append({
                "common_name": t_sp["common_name"],
                "accepted_scientific_name": t_sp["accepted_scientific_name"],
                "simpd_scientific_name": item["scientific_name"],
                "images_in_simpd": item["images"],
                "status": t_sp.get("verification_status", ""),
            })
            total_images_available += item["images"]

    return {
        "dataset_name": "SIMPD V1/V2 (South Indian Medicinal Plants Dataset)",
        "citation": "Arunachalam et al., Data in Brief 61 (2025) 111660",
        "doi": "10.17632/9d89vjcghv.2",
        "total_dataset_images": 2513,
        "total_dataset_species": 20,
        "matched_target_species_count": len(matched),
        "total_matched_images": total_images_available,
        "archive_size_approx": "1.8 GB - 2.4 GB (high-resolution camera imagery)",
        "license": "CC BY-NC 3.0 (Creative Commons Attribution-NonCommercial 3.0 Unported)",
        "commercial_use": False,
        "access_requirements": "Open access download via Mendeley Data direct ZIP / Hugging Face mirror.",
        "matches": matched,
    }
