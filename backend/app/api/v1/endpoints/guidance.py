"""FloraCure – Plant Pathology & Botanical Health Guidance Endpoints
Focuses exclusively on medicinal plant diseases, symptoms, causes, pest infestations,
nutrient deficiencies, and horticultural care/recovery practices.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from backend.app.database.session import get_db
from backend.app.models.herb import Herb
from backend.app.schemas.guidance import (
    PlantGuidanceHerb,
    PlantDiseaseTopicResponse,
    PlantGuidanceSearchResponse,
)

router = APIRouter()

STANDARD_PLANT_HEALTH_DISCLAIMER = (
    "EDUCATIONAL HORTICULTURAL GUIDANCE: FloraCure provides educational guidance on plant symptoms, "
    "common botanical pathologies, and gardening care practices. This guidance does not claim to provide "
    "certified laboratory diagnostic confirmation. Always verify environmental conditions, soil drainage, "
    "and consider local agricultural extension services for severe agricultural blights."
)

PLANT_PATHOLOGY_TOPICS = [
    {
        "id": "leaf-spot-blight",
        "title": "Fungal Foliar Infections (Leaf Spot & Blight)",
        "category": "Fungal Pathology",
        "description": "Common foliar fungal infections affecting medicinal herbs in humid or dense environments.",
        "plant_symptoms": [
            "Small circular or irregular brown, black, or reddish-purple spots on leaves",
            "Yellow halos (chlorotic rings) surrounding dark spots",
            "Premature yellowing and dropping of lower foliage",
            "Rapid spread during prolonged warm, damp conditions",
        ],
        "possible_causes": [
            "Fungal pathogens (e.g. Alternaria, Cercospora, Septoria species)",
            "Overhead watering that leaves foliage wet for extended hours",
            "High ambient humidity combined with inadequate plant spacing and airflow",
        ],
        "disease_management_guidance": [
            "Immediately prune and sanitize tools after removing infected leaves.",
            "Water strictly at the base of the plant or soil level; keep foliage completely dry.",
            "Apply organic bio-fungicides or diluted cold-pressed neem oil (0.5%) as a preventive measure.",
        ],
        "prevention_and_recovery": [
            "Ensure at least 20–30 cm spacing between individual containers or garden beds.",
            "Clean fallen plant debris from around the pot surface to remove overwintering fungal spores.",
            "Increase morning direct sunlight exposure to accelerate leaf drying.",
        ],
        "susceptible_herbs": ["tulsi", "holy basil", "mint", "coriander", "ashwagandha", "fenugreek"],
        "susceptibility_note": "Foliar density and essential oil glands make these species sensitive to persistent leaf wetness.",
    },
    {
        "id": "powdery-mildew",
        "title": "Powdery Mildew & Surface Fungi",
        "category": "Fungal Pathology",
        "description": "Superficial white powdery fungal growth covering leaf surfaces, stems, and tender shoots.",
        "plant_symptoms": [
            "Talcum-powder-like white or grayish patches on upper leaf surfaces",
            "Distorted, curled, or stunted new growth and flower buds",
            "Yellowing, browning, and eventual drying out of affected leaves",
        ],
        "possible_causes": [
            "Erysiphales fungal spore colonization",
            "Warm, dry daytime temperatures accompanied by high relative humidity at night",
            "Stagnant indoor air or shaded, crowded container locations",
        ],
        "disease_management_guidance": [
            "Prune severely mildewed stems and dispose in garbage (do not compost infected tissue).",
            "Spray with a gentle baking soda solution (1 tsp baking soda + 1/2 tsp horticultural soap per liter of water).",
            "Diluted milk spray (1 part milk to 9 parts water) in morning sun creates natural antifungal proteins.",
        ],
        "prevention_and_recovery": [
            "Position herbs where they receive a minimum of 6 hours of direct sunlight.",
            "Use small oscillating fans if growing medicinal herbs indoors or on enclosed balconies.",
            "Avoid excessive high-nitrogen fertilizers which stimulate soft, vulnerable leaf flush.",
        ],
        "susceptible_herbs": ["mint", "pudina", "fenugreek", "methi", "rosemary", "sage"],
        "susceptibility_note": "Herbaceous aromatic foliage can harbor surface mycelium when air circulation is restricted.",
    },
    {
        "id": "root-rot-overwatering",
        "title": "Root Rot & Soil Drainage Disorders",
        "category": "Soil & Moisture Disorders",
        "description": "Subterranean fungal decay caused by waterlogged soil and root oxygen deprivation.",
        "plant_symptoms": [
            "Plant wilts continuously despite the potting soil feeling wet or damp",
            "Lower leaves turn pale yellow, drop, and stems become soft or mushy at the soil line",
            "Stunted growth, lack of new shoots, and foul sour odor from the pot drainage hole",
            "Exposed roots are dark brown or black, slimy, and easily pull apart (healthy roots are firm and white)",
        ],
        "possible_causes": [
            "Pythium, Phytophthora, or Rhizoctonia soil-borne water molds",
            "Potting containers lacking unobstructed drainage holes",
            "Heavy, compacted garden clay soil without perlite or coarse sand",
            "Watering on a rigid schedule rather than checking soil moisture depth",
        ],
        "disease_management_guidance": [
            "Stop watering immediately and allow the root zone to aerate.",
            "Carefully unpot the plant, gently rinse roots, and prune off all rotted, discolored root sections with sanitized shears.",
            "Repot in fresh, sterile, well-draining potting mix (e.g. 50% coco coir/peat, 30% perlite, 20% compost).",
        ],
        "prevention_and_recovery": [
            "Always follow the 'finger test': only water when the top 2.5–5 cm of soil is completely dry.",
            "Never leave pots standing in collection saucers filled with runoff water.",
            "Ensure pots have multiple large drainage holes at the base.",
        ],
        "susceptible_herbs": ["aloe vera", "tulsi", "lavender", "rosemary", "ashwagandha"],
        "susceptibility_note": "Succulent and semi-woody medicinal species are extremely intolerant of saturated root zones.",
    },
    {
        "id": "rust-disease",
        "title": "Rust Disease & Foliar Pustules",
        "category": "Fungal Pathology",
        "description": "Fungal spore infection creating distinctive raised reddish-orange or cinnamon-brown pustules.",
        "plant_symptoms": [
            "Small, raised reddish-orange, golden, or rust-brown pustules on leaf undersides",
            "Corresponding pale yellow chlorotic flecks on the upper leaf surface",
            "Twisted leaves, chlorosis, and premature defoliation in severe outbreaks",
        ],
        "possible_causes": [
            "Puccinia or Uromyces fungal pathogen species",
            "Prolonged leaf wetness combined with moderate temperatures (15°C–24°C)",
            "Air currents carrying airborne rust spores from nearby infected weeds or mint patches",
        ],
        "disease_management_guidance": [
            "Pick off and safely discard all leaves showing rust pustules before spores burst and disperse.",
            "Apply organic sulfur-based garden dust or neem oil emulsion to protect healthy foliage.",
            "Quarantine infected herb pots away from other healthy medicinal plants.",
        ],
        "prevention_and_recovery": [
            "Replace susceptible varieties with rust-resistant botanical cultivars where available.",
            "Never splash water from leaf to leaf during routine garden watering.",
            "Disinfect pruning scissors with 70% isopropyl alcohol between plants.",
        ],
        "susceptible_herbs": ["mint", "lemongrass", "basil", "garlic", "chives"],
        "susceptibility_note": "Mentha species (Pudina) are particularly susceptible to mint rust (Puccinia menthae).",
    },
    {
        "id": "chlorosis-nutrient-deficiency",
        "title": "Chlorosis & Soil Nutrient Deficiencies",
        "category": "Nutrient & Soil Chemistry",
        "description": "Imbalance in essential macronutrients or micronutrients impairing chlorophyll synthesis.",
        "plant_symptoms": [
            "Interveinal chlorosis: leaf veins stay dark green while tissue between veins turns yellow (Iron or Magnesium deficiency)",
            "Uniform light green or pale yellow leaves starting from the oldest lower leaves (Nitrogen deficiency)",
            "Purplish-red discoloration on stems and undersides of leaves, with stunted root development (Phosphorus deficiency)",
            "Brown, scorched, or curled leaf tips and margins (Potassium deficiency or salt burn)",
        ],
        "possible_causes": [
            "Soil pH imbalance (too alkaline >7.5 locks out iron; too acidic <5.5 locks out phosphorus)",
            "Depleted potting soil nutrients in plants that have been in the same pot for >6 months",
            "Root-bound root systems unable to uptake available minerals",
            "Over-fertilizing causing synthetic fertilizer salt accumulation and root burn",
        ],
        "disease_management_guidance": [
            "Test soil pH; maintain an ideal slightly acidic to neutral range (6.0–6.8) for most medicinal herbs.",
            "Feed with a diluted, balanced organic liquid fertilizer (e.g. fish emulsion or compost tea) every 2–4 weeks during active growth.",
            "Apply chelated iron or Epsom salt (magnesium sulfate, 1 tsp per liter) for interveinal yellowing.",
        ],
        "prevention_and_recovery": [
            "Top-dress pots with fresh organic vermicompost every spring and autumn.",
            "Flush pots with pure rainwater or filtered water once a season to leach excess fertilizer salts.",
            "Repot root-bound medicinal herbs into a container 5 cm larger every 1–2 years.",
        ],
        "susceptible_herbs": ["tulsi", "neem", "hibiscus", "ashwagandha", "curry leaf", "lemongrass"],
        "susceptibility_note": "Fast-growing container herbs quickly exhaust micronutrients in limited soil volumes.",
    },
    {
        "id": "sap-sucking-pests",
        "title": "Sap-Sucking Pest Infestations (Mites, Aphids, Whiteflies)",
        "category": "Entomology & Pests",
        "description": "Common microscopic and visible garden insects feeding on plant phloem sap and vectoring viruses.",
        "plant_symptoms": [
            "Fine stippling or yellow speckles across leaf surfaces (Spider mites)",
            "Delicate silken webbing visible on leaf undersides and stem joints",
            "Sticky, shiny residue ('honeydew') on leaves, accompanied by black sooty mold fungus",
            "Clusters of tiny green, black, or peach insects congregating on tender new shoots (Aphids)",
            "Small white moth-like insects that flutter up when the plant is gently shaken (Whiteflies)",
        ],
        "possible_causes": [
            "Dry, dusty microclimates (especially indoors or under protected balcony overhangs)",
            "Absence of natural predatory insects (ladybugs, lacewings, predatory mites)",
            "Introducing newly purchased plants from nurseries without a 14-day quarantine period",
        ],
        "disease_management_guidance": [
            "Blast foliage with a strong jet of water (especially undersides) to physically dislodge pests.",
            "Spray with insecticidal soap or a 1% pure cold-pressed neem oil solution with mild castile soap emulsifier.",
            "Wipe mealybugs or scale with a cotton swab dipped in 70% rubbing alcohol.",
        ],
        "prevention_and_recovery": [
            "Inspect leaf undersides weekly with a magnifying glass for early detection.",
            "Misting foliage periodically raises humidity and discourages dry-loving spider mites.",
            "Isolate any newly acquired nursery specimens for two weeks before placing near garden herbs.",
        ],
        "susceptible_herbs": ["tulsi", "mint", "hibiscus", "curry leaf", "aloe vera", "giloy"],
        "susceptibility_note": "Soft succulent shoots and tender medicinal foliage provide prime feeding sites for insect colonies.",
    },
]


def _match_herbs_for_plant_topic(herb_names: List[str], note: str, db: Session) -> List[PlantGuidanceHerb]:
    """Retrieves matching catalog herbs commonly susceptible to or cultivated with this pathology."""
    conditions = []
    for name in herb_names:
        term = f"%{name.strip()}%"
        conditions.append(Herb.common_name.ilike(term))
        conditions.append(Herb.scientific_name.ilike(term))

    herbs = (
        db.query(Herb)
        .options(joinedload(Herb.images))
        .filter(or_(*conditions))
        .limit(6)
        .all()
    )

    matches = []
    for h in herbs:
        img = h.images[0].file_path if h.images else None
        matches.append(
            PlantGuidanceHerb(
                id=h.id,
                common_name=h.common_name,
                scientific_name=h.scientific_name,
                family=h.family,
                cultivation_notes=h.description,
                susceptibility_context=note,
                default_image=img,
            )
        )
    return matches


@router.get("/topics", response_model=List[PlantDiseaseTopicResponse], summary="List Plant Pathology & Plant Health Guidance Topics")
def list_plant_disease_topics(db: Session = Depends(get_db)):
    """Returns educational plant health, disease symptoms, causes, and botanical care guidance."""
    results = []
    for cfg in PLANT_PATHOLOGY_TOPICS:
        relevant_herbs = _match_herbs_for_plant_topic(cfg["susceptible_herbs"], cfg["susceptibility_note"], db)
        results.append(
            PlantDiseaseTopicResponse(
                id=cfg["id"],
                title=cfg["title"],
                category=cfg["category"],
                description=cfg["description"],
                plant_symptoms=cfg["plant_symptoms"],
                possible_causes=cfg["possible_causes"],
                disease_management_guidance=cfg["disease_management_guidance"],
                prevention_and_recovery=cfg["prevention_and_recovery"],
                relevant_herbs=relevant_herbs,
                diagnostic_disclaimer=STANDARD_PLANT_HEALTH_DISCLAIMER,
            )
        )
    return results


@router.get("/search", response_model=PlantGuidanceSearchResponse, summary="Search Plant Health Guidance by Plant Symptom")
def search_plant_guidance(
    q: str = Query(..., min_length=2, max_length=100, description="Plant symptom or problem (e.g., yellow leaves, spots, wilting, mites)"),
    db: Session = Depends(get_db),
):
    query_str = q.strip().lower()

    matched_topics = []
    for cfg in PLANT_PATHOLOGY_TOPICS:
        searchable_text = (
            cfg["title"]
            + " "
            + cfg["category"]
            + " "
            + cfg["description"]
            + " "
            + " ".join(cfg["plant_symptoms"])
            + " "
            + " ".join(cfg["possible_causes"])
            + " "
            + " ".join(cfg["susceptible_herbs"])
        ).lower()

        # Check if any word in query matches
        words = query_str.split()
        if any(w in searchable_text for w in words):
            relevant_herbs = _match_herbs_for_plant_topic(cfg["susceptible_herbs"], cfg["susceptibility_note"], db)
            matched_topics.append(
                PlantDiseaseTopicResponse(
                    id=cfg["id"],
                    title=cfg["title"],
                    category=cfg["category"],
                    description=cfg["description"],
                    plant_symptoms=cfg["plant_symptoms"],
                    possible_causes=cfg["possible_causes"],
                    disease_management_guidance=cfg["disease_management_guidance"],
                    prevention_and_recovery=cfg["prevention_and_recovery"],
                    relevant_herbs=relevant_herbs,
                    diagnostic_disclaimer=STANDARD_PLANT_HEALTH_DISCLAIMER,
                )
            )

    return PlantGuidanceSearchResponse(
        query=q,
        total_matches=len(matched_topics),
        disclaimer=STANDARD_PLANT_HEALTH_DISCLAIMER,
        results=matched_topics,
    )
