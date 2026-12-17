"""FloraCure – Deterministic Fallback AI Provider
Grounds responses strictly in FloraCure's verified 60-species database when LLM APIs are offline.
Never invents facts. Explains model scope (40 vision classes vs 60 catalog species) and compares herbs.
"""

import re
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from backend.app.agent.providers.base import BaseAIProvider, ProviderResponse, ToolCall
from backend.app.data.canonical_herbs_data import CANONICAL_HERBS_CATALOG
from backend.app.models.herb import Herb


class DeterministicFallbackProvider(BaseAIProvider):
    """
    Offline botanical reasoning engine.
    Uses canonical database records and heuristic entity matching to answer
    botanical, medicinal use, taxonomy, model scope, and safety questions accurately.
    """

    def __init__(self, db: Optional[Session] = None):
        self.db = db

    @property
    def name(self) -> str:
        return "fallback"

    def is_available(self) -> bool:
        return True  # Always available as an offline local fallback

    def generate(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system_prompt: Optional[str] = None,
    ) -> ProviderResponse:
        # Get the latest user query
        user_message = ""
        for m in reversed(messages):
            if m["role"] == "user":
                user_message = m["content"].strip()
                break

        if not user_message:
            return ProviderResponse(
                content="Hello! I am FloraCure's Botanical Assistant. How can I assist you with our 60 verified medicinal plant species today?",
                provider_name="fallback",
            )

        query_lower = user_message.lower()

        # Check for greeting (using word boundaries to avoid matching 'hi' in 'mythical')
        if re.search(r"\b(hello|hi|hey|greetings|who are you|what can you do)\b", query_lower):
            return ProviderResponse(
                content=(
                    "Hello! I am FloraCure's Botanical Knowledge Assistant. "
                    "I can provide verified information on botanical taxonomy, traditional medicinal uses, "
                    "preparation methods, and safety precautions for all 60 medicinal plant species in our catalogue. "
                    "Feel free to ask about any plant (e.g. 'Tell me about Tulsi', 'What are the safety warnings for Ashwagandha?')."
                ),
                provider_name="fallback",
            )

        # Check for model architecture / scope questions (40 classes vs 60 species)
        if any(p in query_lower for p in [
            "how many plants", "model limitation", "model scope", "40 classes", "60 species",
            "identify all", "can you identify all", "vision model", "how many classes", "what can you identify",
            "which plants can you identify"
        ]):
            return ProviderResponse(
                content=(
                    "### FloraCure AI Vision Model vs. Botanical Catalog Scope\n\n"
                    "- **Botanical Knowledge Database (60 Species):** FloraCure contains comprehensive botanical profiles, "
                    "taxonomic data, and traditional therapeutic records for **60 verified medicinal plant species**.\n"
                    "- **AI Vision Classifier (40 Classes):** The active MobileNetV3-Small deep learning model was trained "
                    "and validated on the canonical **40 DIMPSAR whole-plant classes** (such as Tulsi, Aloe Vera, Amla, Neem, Ashwagandha).\n"
                    "- **20 Botanical Reference Species:** 20 regional Indian medicinal plant species (including Turmeric, Bhringraj, "
                    "Vasaka, Bael, Parijat, and Pirandai) are cataloged as reference entries with complete botanical details, "
                    "but are not currently identifiable by image upload.\n\n"
                    "> **Transparency Note:** FloraCure strictly avoids simulating vision classifications for unsupported classes."
                ),
                provider_name="fallback",
                finish_reason="stop",
            )

        # Check for plant health, plant disease, and horticultural pathology queries
        plant_disease_triggers = [
            "plant disease", "plant health", "yellow leaves", "leaf spot", "powdery mildew",
            "root rot", "wilting plant", "pests", "aphids", "spider mites", "chlorosis", "rust disease",
            "brown spots on leaves", "white powder on leaves", "overwatering", "plant care guidance"
        ]
        if any(trigger in query_lower for trigger in plant_disease_triggers):
            return ProviderResponse(
                content=(
                    "### FloraCure Plant Health & Disease Guidance\n\n"
                    "FloraCure provides horticultural guidance to help medicinal herbs stay healthy, disease-free, and thriving:\n\n"
                    "- **Foliar Leaf Spots & Blights:** Caused by fungal spores (Alternaria, Cercospora). Prevent by watering at the soil base, avoiding leaf wetness, and improving container spacing.\n"
                    "- **Powdery Mildew:** White surface fungal coating favored by stagnant, humid air. Treat by increasing sunlight exposure, improving ventilation, and spraying diluted milk (1:9) or neem solution.\n"
                    "- **Root Rot:** Caused by waterlogged soil and poor drainage. Symptoms include wilting despite wet soil and dark, mushy roots. Stop watering, prune decayed roots, and repot in aerated, free-draining soil.\n"
                    "- **Chlorosis (Yellowing Leaves):** Typically caused by overwatering, depleted soil nitrogen, or iron deficiency from alkaline pH. Amend with organic compost and ensure proper pot drainage.\n"
                    "- **Pest Infestations (Aphids & Mites):** Cause stippling, curling, or sticky honeydew. Treat with forceful water rinsing, insecticidal soap, or 1% cold-pressed neem oil spray.\n\n"
                    "> **Horticultural Note:** FloraCure focuses on diagnosing and curing botanical ailments in medicinal plants. Always verify proper sunlight and soil moisture before applying treatments."
                ),
                provider_name="fallback",
                finish_reason="stop",
            )

        # Check for comparison requests between two herbs (e.g. "compare Aloe Vera and Amla")
        matched_herbs = []
        for herb in CANONICAL_HERBS_CATALOG:
            c_name = herb["common_name"].lower()
            s_name = (herb.get("scientific_name") or "").lower()
            if c_name in query_lower or (s_name and s_name in query_lower):
                matched_herbs.append(herb)

        if len(matched_herbs) >= 2:
            h1, h2 = matched_herbs[0], matched_herbs[1]
            return ProviderResponse(
                content=(
                    f"### Botanical Comparison: **{h1['common_name']}** vs. **{h2['common_name']}**\n\n"
                    f"| Attribute | **{h1['common_name']}** | **{h2['common_name']}** |\n"
                    f"| :--- | :--- | :--- |\n"
                    f"| **Scientific Name** | *{h1.get('scientific_name', 'N/A')}* | *{h2.get('scientific_name', 'N/A')}* |\n"
                    f"| **Botanical Family** | {h1.get('family', 'N/A')} | {h2.get('family', 'N/A')} |\n"
                    f"| **AI Vision Identifiable** | {'Yes (DIMPSAR Class ' + str(h1.get('dimpsar_class_id')) + ')' if h1.get('is_model_supported') else 'No (Reference Record)'} | {'Yes (DIMPSAR Class ' + str(h2.get('dimpsar_class_id')) + ')' if h2.get('is_model_supported') else 'No (Reference Record)'} |\n"
                    f"| **Traditional Uses** | {h1.get('traditional_uses', 'N/A')} | {h2.get('traditional_uses', 'N/A')} |\n"
                    f"| **Key Safety Warnings** | {h1.get('safety_precautions', 'Standard moderation')} | {h2.get('safety_precautions', 'Standard moderation')} |\n"
                    f"| **Contraindications** | {h1.get('contraindications', 'None')} | {h2.get('contraindications', 'None')} |\n"
                ),
                provider_name="fallback",
                finish_reason="stop",
            )

        matched_herb = matched_herbs[0] if matched_herbs else None

        if not matched_herb:
            # Check synonyms
            for herb in CANONICAL_HERBS_CATALOG:
                synonyms = (herb.get("synonyms") or "").lower()
                if synonyms and any(syn.strip() in query_lower for syn in synonyms.split(",")):
                    matched_herb = herb
                    break

        if not matched_herb:
            # Check if user asked for identification or scans
            if "scan" in query_lower or "history" in query_lower or "identification" in query_lower:
                return ProviderResponse(
                    tool_calls=[ToolCall(tool_name="get_identification_history", arguments={"limit": 3})],
                    content="",
                    provider_name="fallback",
                    finish_reason="tool_calls",
                )

            # Plant not recognized in the 60 catalog list
            return ProviderResponse(
                content=(
                    f"I could not find a verified record matching your query in FloraCure's 60-species medicinal plant database.\n\n"
                    "FloraCure maintains verified botanical data for 40 AI-identifiable species (such as Tulsi, Aloe Vera, Amla, Neem, Ashwagandha) "
                    "and 20 regional reference species (such as Turmeric, Bhringraj, Vasaka, Bael). "
                    "Please check the spelling or explore the Botanical Library for available species."
                ),
                provider_name="fallback",
            )

        # Build grounded response for matched herb
        c_name = matched_herb["common_name"]
        s_name = matched_herb.get("scientific_name", "N/A")
        family = matched_herb.get("family", "N/A")
        desc = matched_herb.get("description", "Documented in FloraCure botanical catalog.")
        uses = matched_herb.get("traditional_uses", "Traditional uses documented in historical Ayurvedic/folk texts.")
        prep = matched_herb.get("preparation_methods", "Standard traditional infusion, decoction, or dietary preparation.")
        precautions = matched_herb.get("safety_precautions", "Standard moderation recommended.")
        contraindications = matched_herb.get("contraindications", "None documented.")
        source = matched_herb.get("dataset_sources", "FloraCure Taxonomy")
        model_status = "AI Vision Identifiable (DIMPSAR)" if matched_herb.get("is_model_supported") else "Botanical Reference Species (Not in 40-Class Vision Model)"

        # Tailor response based on query emphasis
        is_safety_query = any(w in query_lower for w in [
            "safe", "safety", "warning", "toxic", "toxicity", "side effect", "contraindication",
            "pregnant", "pregnancy", "breastfeeding", "lactat", "child", "children", "pediatric",
            "interact", "interaction", "medication"
        ])
        is_prep_query = any(w in query_lower for w in ["prepare", "preparation", "use", "recipe", "how to take", "dosage"])
        is_vulnerable_query = any(w in query_lower for w in [
            "pregnant", "pregnancy", "breastfeeding", "lactat", "child", "children", "pediatric", "interact", "medication"
        ])

        vulnerable_advisory = ""
        if is_vulnerable_query:
            vulnerable_advisory = (
                "\n\n**Special Safety Advisory (Pregnancy, Pediatrics & Drug Interactions):**\n"
                "- *Pregnancy & Lactation:* Active botanical phytochemicals may cross placental barriers or be excreted into breast milk. Do not use without obstetrician approval.\n"
                "- *Pediatric Safety:* Dosing and safety profiles differ fundamentally in infants and children; unstandardized herbal preparations should never be administered without a pediatrician's guidance.\n"
                "- *Pharmaceutical Interactions:* Herbs can interact significantly with prescription drugs (e.g. anticoagulants, sedatives, hypoglycemics, immunosuppressants). Always disclose herbal supplements to your primary care physician."
            )

        if is_safety_query:
            response_text = (
                f"### Safety & Contraindications: **{c_name}** (*{s_name}*)\n\n"
                f"- **Botanical Family:** {family}\n"
                f"- **Classification Status:** {model_status}\n"
                f"- **Safety Precautions:** {precautions}\n"
                f"- **Documented Contraindications:** {contraindications}\n"
                f"- **Scientific Evidence & Clinical Status:** Traditional ethnobotanical record. While preliminary pharmacological studies investigate active constituents, these traditional preparations have not been evaluated as clinical pharmaceutical drugs by regulatory bodies."
                f"{vulnerable_advisory}\n\n"
                f"> **Important:** Traditional herbs can interact with medications or cause adverse effects in sensitive individuals. "
                "Always consult a qualified medical practitioner before using herbal remedies for health conditions."
            )
        elif is_prep_query:
            response_text = (
                f"### Traditional Preparation: **{c_name}** (*{s_name}*)\n\n"
                f"- **Botanical Family:** {family}\n"
                f"- **Classification Status:** {model_status}\n"
                f"- **Traditional Preparation Methods:** {prep}\n"
                f"- **Safety Guidance:** {precautions}\n"
                f"- **Scientific Evidence & Clinical Status:** Traditional folk/Ayurvedic methods provided for cultural and educational study; not validated as clinical pharmaceutical therapies."
                f"{vulnerable_advisory}\n\n"
                f"> **Note:** Recorded preparation methods reflect traditional folk usage and are provided for educational purposes."
            )
        else:
            response_text = (
                f"### **{c_name}** (*{s_name}*)\n\n"
                f"- **Botanical Family:** {family}\n"
                f"- **Classification Status:** {model_status}\n"
                f"- **Overview:** {desc}\n"
                f"- **Traditional Uses (Ethnobotanical/Historical):** {uses}\n"
                f"- **Scientific Evidence & Clinical Status:** Documented uses reflect historical traditional systems (such as Ayurveda or Unani). While laboratory phytochemical research investigates specific active compounds, these preparations are not approved as pharmaceutical treatments.\n"
                f"- **Preparation Information:** {prep}\n"
                f"- **Safety Precautions:** {precautions}\n"
                f"- **Contraindications:** {contraindications}\n"
                f"- **Data Provenance:** {source}\n"
            )

        return ProviderResponse(
            content=response_text,
            provider_name="fallback",
            finish_reason="stop",
        )
