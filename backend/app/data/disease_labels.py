"""FloraCure v2.1 Plant Disease Dataset & Label Definitions.

Maps CC0-1.0 PlantVillage pathology classes into 8 crop-agnostic botanical
disease/health conditions aligned with FloraCure's plant pathology guidance.
"""

from __future__ import annotations

DISEASE_CLASSES = [
    {
        "class_id": 0,
        "key": "Healthy_Leaf",
        "display_name": "Healthy Foliage",
        "is_healthy": True,
        "severity_level": "none",
        "guidance_topic_id": None,
        "summary": "Leaves show normal coloration and structural integrity without visible lesions, pustules, or surface mycelium.",
        "source_folders": [
            "Apple___healthy",
            "Grape___healthy",
            "Peach___healthy",
            "Pepper,_bell___healthy",
            "Strawberry___healthy",
            "Tomato___healthy",
        ],
    },
    {
        "class_id": 1,
        "key": "Leaf_Spot",
        "display_name": "Fungal & Bacterial Leaf Spot",
        "is_healthy": False,
        "severity_level": "moderate",
        "guidance_topic_id": "leaf-spot-blight",
        "summary": "Distinct circular or angular dark spots, shot-hole lesions, or bacterial speckling with chlorotic halos.",
        "source_folders": [
            "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)",
            "Peach___Bacterial_spot",
            "Pepper,_bell___Bacterial_spot",
            "Tomato___Bacterial_spot",
            "Tomato___Septoria_leaf_spot",
            "Tomato___Target_Spot",
        ],
    },
    {
        "class_id": 2,
        "key": "Early_Blight",
        "display_name": "Early Blight & Leaf Scorch",
        "is_healthy": False,
        "severity_level": "moderate",
        "guidance_topic_id": "leaf-spot-blight",
        "summary": "Concentric brown target rings or necrotic marginal leaf scorching progressively affecting older foliage.",
        "source_folders": [
            "Potato___Early_blight",
            "Strawberry___Leaf_scorch",
            "Tomato___Early_blight",
        ],
    },
    {
        "class_id": 3,
        "key": "Late_Blight",
        "display_name": "Late Blight & Black Rot",
        "is_healthy": False,
        "severity_level": "high",
        "guidance_topic_id": "leaf-spot-blight",
        "summary": "Expanding water-soaked dark blotches and necrotic rot patches that spread rapidly under cool, damp conditions.",
        "source_folders": [
            "Apple___Black_rot",
            "Grape___Black_rot",
            "Potato___Late_blight",
            "Tomato___Late_blight",
        ],
    },
    {
        "class_id": 4,
        "key": "Powdery_Mildew",
        "display_name": "Powdery Mildew",
        "is_healthy": False,
        "severity_level": "moderate",
        "guidance_topic_id": "powdery-mildew",
        "summary": "Superficial white to gray talcum-like fungal patches covering upper leaf surfaces and young shoots.",
        "source_folders": [
            "Cherry_(including_sour)___Powdery_mildew",
            "Squash___Powdery_mildew",
        ],
    },
    {
        "class_id": 5,
        "key": "Rust_Disease",
        "display_name": "Fungal Rust",
        "is_healthy": False,
        "severity_level": "moderate",
        "guidance_topic_id": "rust-disease",
        "summary": "Raised orange, yellow, or cinnamon-brown spore pustules accompanied by localized chlorotic flecking.",
        "source_folders": [
            "Apple___Cedar_apple_rust",
            "Corn_(maize)___Common_rust_",
        ],
    },
    {
        "class_id": 6,
        "key": "Spider_Mite_Pest",
        "display_name": "Spider Mite & Sap-Sucking Pest Damage",
        "is_healthy": False,
        "severity_level": "moderate",
        "guidance_topic_id": "sap-sucking-pests",
        "summary": "Fine pale stippling, bronzing, and pinpoint feeding injury characteristic of spider mites or sap-sucking pests.",
        "source_folders": [
            "Tomato___Spider_mites Two-spotted_spider_mite",
        ],
    },
    {
        "class_id": 7,
        "key": "Viral_Yellowing_Curl",
        "display_name": "Viral Yellowing, Curl & Chlorosis",
        "is_healthy": False,
        "severity_level": "high",
        "guidance_topic_id": "chlorosis-nutrient-deficiency",
        "summary": "Mottled yellowing mosaic patterns, upward leaf curling, or asymmetric chlorotic distortion.",
        "source_folders": [
            "Orange___Haunglongbing_(Citrus_greening)",
            "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
            "Tomato___Tomato_mosaic_virus",
        ],
    },
]

DISEASE_CLASSES_BY_ID = {item["class_id"]: item for item in DISEASE_CLASSES}
DISEASE_CLASSES_BY_KEY = {item["key"]: item for item in DISEASE_CLASSES}
