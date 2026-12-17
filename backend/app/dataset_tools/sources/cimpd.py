"""Central India Medicinal Plant Dataset (CIMPD) metadata inspector.

Investigates Data in Brief publication (Singh, Tomar, Tiwari et al., 2025; DOI: 10.1016/j.dib.2025.112154):
9,130 leaf images across 23 medicinal plant species with healthy vs unhealthy labels.

NOTE ON PHOTOGRAPHIC CONDITIONS:
Images in CIMPD were captured under a fixed laboratory setup: excised leaves placed flat
against a white paper background under uniform/controlled lighting to isolate leaf features.
It does NOT provide in-situ natural outdoor field diversity.
"""

from typing import Dict, List, Any

# Canonical 23 species in CIMPD Table 3
CIMPD_CATALOGUE = [
    {"common_name": "Guava", "scientific_name": "Psidium guajava", "healthy": 127, "unhealthy": 62},
    {"common_name": "Hibiscus", "scientific_name": "Hibiscus rosa-sinensis", "healthy": 101, "unhealthy": 66},
    {"common_name": "Lemon", "scientific_name": "Citrus limon", "healthy": 104, "unhealthy": 68},
    {"common_name": "Rose", "scientific_name": "Rosa damascena", "healthy": 169, "unhealthy": 75},
    {"common_name": "Tulsi", "scientific_name": "Ocimum tenuiflorum", "healthy": 355, "unhealthy": 200},
    {"common_name": "Ashoka", "scientific_name": "Saraca asoca", "healthy": 213, "unhealthy": 133},
    {"common_name": "Harsingar / Parijat", "scientific_name": "Nyctanthes arbor-tristis", "healthy": 312, "unhealthy": 198},
    {"common_name": "Marigold", "scientific_name": "Tagetes erecta", "healthy": 186, "unhealthy": 0},
    {"common_name": "Jackfruit", "scientific_name": "Artocarpus heterophyllus", "healthy": 211, "unhealthy": 87},
    {"common_name": "Bamboo", "scientific_name": "Bambusa vulgaris", "healthy": 102, "unhealthy": 0},
    {"common_name": "Nasturtium", "scientific_name": "Tropaeolum majus", "healthy": 263, "unhealthy": 161},
    {"common_name": "Barleria / Vajradanti", "scientific_name": "Barleria cristata", "healthy": 284, "unhealthy": 0},
    {"common_name": "Scarlet Sage", "scientific_name": "Salvia coccinea", "healthy": 299, "unhealthy": 163},
    {"common_name": "Kachnar", "scientific_name": "Bauhinia variegata", "healthy": 327, "unhealthy": 182},
    {"common_name": "Snapdragon", "scientific_name": "Antirrhinum majus", "healthy": 172, "unhealthy": 158},
    {"common_name": "Satyanashi", "scientific_name": "Argemone mexicana", "healthy": 335, "unhealthy": 183},
    {"common_name": "Flaming Glory Bower", "scientific_name": "Clerodendrum splendens", "healthy": 295, "unhealthy": 198},
    {"common_name": "Custard Apple", "scientific_name": "Annona squamosa", "healthy": 367, "unhealthy": 255},
    {"common_name": "Mint", "scientific_name": "Mentha spicata", "healthy": 240, "unhealthy": 0},
    {"common_name": "Lantana", "scientific_name": "Lantana camara", "healthy": 456, "unhealthy": 213},
    {"common_name": "Bael", "scientific_name": "Aegle marmelos", "healthy": 358, "unhealthy": 201},
    {"common_name": "Curry Tree", "scientific_name": "Murraya koenigii", "healthy": 400, "unhealthy": 200},
    {"common_name": "Makoy / Ganike", "scientific_name": "Solanum nigrum", "healthy": 410, "unhealthy": 241},
]


def inspect_cimpd_overlap(target_species: List[Dict[str, str]]) -> Dict[str, Any]:
    """Compare CIMPD species with FloraCure target list and preserve disease annotations."""
    matched = []
    total_healthy = 0
    total_unhealthy = 0

    target_map = {sp["accepted_scientific_name"].lower(): sp for sp in target_species}

    for item in CIMPD_CATALOGUE:
        sci = item["scientific_name"].lower()
        if sci in target_map:
            t_sp = target_map[sci]
            matched.append({
                "common_name": t_sp["common_name"],
                "accepted_scientific_name": t_sp["accepted_scientific_name"],
                "healthy_images": item["healthy"],
                "unhealthy_images": item["unhealthy"],
                "total_images": item["healthy"] + item["unhealthy"],
                "status": t_sp.get("verification_status", ""),
            })
            total_healthy += item["healthy"]
            total_unhealthy += item["unhealthy"]

    return {
        "dataset_name": "CIMPD (Central India Medicinal Plant Dataset)",
        "citation": "Singh et al., Data in Brief (2025) 112154",
        "doi": "10.1016/j.dib.2025.112154",
        "total_dataset_images": 9130,
        "total_dataset_species": 23,
        "matched_target_species_count": len(matched),
        "total_matched_images": total_healthy + total_unhealthy,
        "healthy_count": total_healthy,
        "unhealthy_count": total_unhealthy,
        "archive_size_approx": "1.2 GB - 1.5 GB",
        "license": "CC BY 4.0 (Creative Commons Attribution 4.0 International)",
        "photographic_conditions": "Controlled laboratory setup: excised leaves placed flat against white paper background under uniform artificial lighting.",
        "background_type": "Controlled (White Background)",
        "access_requirements": "Open access repository via Kaggle / Mendeley Data mirror.",
        "matches": matched,
    }
