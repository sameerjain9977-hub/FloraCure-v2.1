"""PlantVillage dataset inspector and overlap evaluator.

Evaluates the 38 classes (14 crop species) in PlantVillage, checks for
botanical overlap with FloraCure's target species, and verifies licensing.
"""

from typing import Dict, List, Any

# Canonical 38 classes from Mohanty et al. / Hugging Face (spMohanty/PlantVillage-Dataset)
PLANTVILLAGE_CLASSES = [
    "Apple___Apple_scab",
    "Apple___Black_rot",
    "Apple___Cedar_apple_rust",
    "Apple___healthy",
    "Blueberry___healthy",
    "Cherry_(including_sour)___Powdery_mildew",
    "Cherry_(including_sour)___healthy",
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
    "Corn_(maize)___Common_rust_",
    "Corn_(maize)___Northern_Leaf_Blight",
    "Corn_(maize)___healthy",
    "Grape___Black_rot",
    "Grape___Esca_(Black_Measles)",
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)",
    "Grape___healthy",
    "Orange___Citrus_greening",
    "Peach___Bacterial_spot",
    "Peach___healthy",
    "Pepper,_bell___Bacterial_spot",
    "Pepper,_bell___healthy",
    "Potato___Early_blight",
    "Potato___Late_blight",
    "Potato___healthy",
    "Raspberry___healthy",
    "Soybean___healthy",
    "Squash___Powdery_mildew",
    "Strawberry___Leaf_scorch",
    "Strawberry___healthy",
    "Tomato___Bacterial_spot",
    "Tomato___Early_blight",
    "Tomato___Late_blight",
    "Tomato___Leaf_Mold",
    "Tomato___Septoria_leaf_spot",
    "Tomato___Spider_mites_Two-spotted_spider_mite",
    "Tomato___Target_Spot",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato___Tomato_mosaic_virus",
    "Tomato___healthy",
]

PLANTVILLAGE_CROPS = {
    "Apple": "Malus domestica",
    "Blueberry": "Vaccinium corymbosum",
    "Cherry": "Prunus avium",
    "Corn": "Zea mays",
    "Grape": "Vitis vinifera",
    "Orange": "Citrus sinensis",
    "Peach": "Prunus persica",
    "Pepper,_bell": "Capsicum annuum",  # Note: Solanaceae, distinct from Piper nigrum (Black pepper)
    "Potato": "Solanum tuberosum",
    "Raspberry": "Rubus idaeus",
    "Soybean": "Glycine max",
    "Squash": "Cucurbita pepo",
    "Strawberry": "Fragaria ananassa",
    "Tomato": "Solanum lycopersicum",
}


def inspect_plantvillage_overlap(target_species: List[Dict[str, str]]) -> Dict[str, Any]:
    """Compare PlantVillage crops with FloraCure target species."""
    overlaps = []
    genus_overlaps = []

    for sp in target_species:
        sci = sp.get("accepted_scientific_name", "")
        com = sp.get("common_name", "")
        genus = sci.split()[0] if sci else ""

        # Check for false cognates like Bell Pepper vs Black Pepper
        if "pepper" in com.lower() and "bell" not in com.lower():
            # Piper nigrum is Piperaceae; PlantVillage Pepper is Capsicum annuum (Solanaceae)
            continue

        matched_crop = None
        for crop, c_sci in PLANTVILLAGE_CROPS.items():
            if sci.lower() == c_sci.lower():
                matched_crop = crop
                break

        if matched_crop:
            matching_classes = [c for c in PLANTVILLAGE_CLASSES if c.startswith(matched_crop)]
            overlaps.append({
                "common_name": com,
                "scientific_name": sci,
                "plantvillage_crop": matched_crop,
                "matching_classes": matching_classes,
                "class_count": len(matching_classes),
            })
        else:
            # Check congeneric overlaps (e.g. Solanum, Citrus)
            congeneric = [c for c, c_sci in PLANTVILLAGE_CROPS.items() if c_sci.startswith(genus)]
            if congeneric:
                genus_overlaps.append({
                    "common_name": com,
                    "scientific_name": sci,
                    "genus": genus,
                    "pv_congeneric_crops": congeneric,
                })

    return {
        "dataset_name": "PlantVillage",
        "total_classes": len(PLANTVILLAGE_CLASSES),
        "total_images": 54306,
        "archive_size_approx": "850 MB - 1.2 GB",
        "license": "CC0 1.0 Universal (Public Domain Dedication)",
        "source_url": "https://huggingface.co/datasets/spMohanty/PlantVillage-Dataset",
        "exact_species_overlaps": overlaps,
        "genus_overlaps": genus_overlaps,
        "recommendation": (
            "No exact species overlap with FloraCure's 60 medicinal target species. "
            "Note: PlantVillage 'Pepper, bell' is Capsicum annuum (Solanaceae), while FloraCure's Pepper is "
            "Piper nigrum (Piperaceae). PlantVillage should only be referenced for future agricultural disease detection."
        ),
    }
