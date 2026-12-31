"""FloraCure – Safe Botanical Tool Registry
Restricted tool functions with strict Pydantic argument validation and user ownership scoping.
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.app.api.v1.endpoints.guidance import PLANT_PATHOLOGY_TOPICS
from backend.app.models.herb import Herb
from backend.app.models.identification import IdentificationHistory


# ==============================================================================
# Tool Argument Schemas
# ==============================================================================

class SearchHerbsArgs(BaseModel):
    query: str = Field(..., min_length=1, max_length=100, description="Herb name, scientific name, or keyword")
    family: Optional[str] = Field(default=None, max_length=100, description="Optional botanical family filter")


class GetHerbDetailsArgs(BaseModel):
    herb_id: Optional[int] = Field(default=None, description="Integer ID of the herb")
    common_name: Optional[str] = Field(default=None, max_length=100, description="Common name of the herb")


class GetHerbSafetyArgs(BaseModel):
    herb_id: Optional[int] = Field(default=None, description="Integer ID of the herb")
    common_name: Optional[str] = Field(default=None, max_length=100, description="Common name of the herb")


class GetIdentificationHistoryArgs(BaseModel):
    limit: int = Field(default=5, ge=1, le=10, description="Maximum number of recent scans to retrieve")


class GetIdentificationDetailsArgs(BaseModel):
    scan_id: str = Field(..., min_length=1, max_length=64, description="UUID of the scan record")


class SearchPlantPathologyArgs(BaseModel):
    query: str = Field(..., min_length=1, max_length=120, description="Plant symptom, disease, pest, or soil disorder")


# ==============================================================================
# Tool Implementations
# ==============================================================================

def tool_search_herbs(db: Session, args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    try:
        validated = SearchHerbsArgs(**args)
    except ValidationError as err:
        return {"error": f"Invalid arguments for search_herbs: {err}"}

    pattern = f"%{validated.query.strip()}%"
    q = db.query(Herb).filter(
        or_(
            Herb.common_name.ilike(pattern),
            Herb.scientific_name.ilike(pattern),
            Herb.family.ilike(pattern),
            Herb.synonyms.ilike(pattern),
        )
    )
    if validated.family:
        q = q.filter(Herb.family.ilike(f"%{validated.family.strip()}%"))

    matches = q.limit(6).all()
    return {
        "count": len(matches),
        "results": [
            {
                "id": h.id,
                "common_name": h.common_name,
                "scientific_name": h.scientific_name,
                "family": h.family,
                "synonyms": h.synonyms,
                "is_model_supported": h.is_model_supported,
                "dataset_sources": h.dataset_sources,
                "brief_description": (h.description[:140] + "...") if h.description else None,
            }
            for h in matches
        ],
    }


def tool_get_herb_details(db: Session, args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    try:
        validated = GetHerbDetailsArgs(**args)
    except ValidationError as err:
        return {"error": f"Invalid arguments for get_herb_details: {err}"}

    if validated.herb_id is not None:
        herb = db.query(Herb).filter(Herb.id == validated.herb_id).first()
    elif validated.common_name:
        herb = db.query(Herb).filter(Herb.common_name.ilike(validated.common_name.strip())).first()
    else:
        return {"error": "Must provide either herb_id or common_name"}

    if not herb:
        return {"found": False, "message": "No matching herb found in FloraCure botanical catalog"}

    return {
        "found": True,
        "id": herb.id,
        "common_name": herb.common_name,
        "scientific_name": herb.scientific_name,
        "family": herb.family,
        "synonyms": herb.synonyms,
        "description": herb.description,
        "traditional_uses": herb.traditional_uses,
        "preparation_methods": herb.preparation_methods,
        "safety_precautions": herb.safety_precautions,
        "contraindications": herb.contraindications,
        "gbif_taxon_key": herb.gbif_taxon_key,
        "inaturalist_taxon_id": herb.inaturalist_taxon_id,
        "is_model_supported": herb.is_model_supported,
        "dataset_sources": herb.dataset_sources,
        "attribution": herb.attribution,
    }


def tool_get_herb_safety_information(db: Session, args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    try:
        validated = GetHerbSafetyArgs(**args)
    except ValidationError as err:
        return {"error": f"Invalid arguments for get_herb_safety_information: {err}"}

    if validated.herb_id is not None:
        herb = db.query(Herb).filter(Herb.id == validated.herb_id).first()
    elif validated.common_name:
        herb = db.query(Herb).filter(Herb.common_name.ilike(validated.common_name.strip())).first()
    else:
        return {"error": "Must provide either herb_id or common_name"}

    if not herb:
        return {"found": False, "message": "No matching herb found in botanical records"}

    return {
        "found": True,
        "common_name": herb.common_name,
        "scientific_name": herb.scientific_name,
        "family": herb.family,
        "safety_precautions": herb.safety_precautions or "No specific toxicity warnings recorded.",
        "contraindications": herb.contraindications or "No documented absolute contraindications.",
        "regulatory_status": "Educational botanical reference; not evaluated by FDA/regulatory drug authorities.",
    }


def tool_get_identification_history(db: Session, args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """Retrieve user's recent scans strictly scoped to user_id."""
    try:
        validated = GetIdentificationHistoryArgs(**args)
    except ValidationError as err:
        return {"error": f"Invalid arguments for get_identification_history: {err}"}

    scans = (
        db.query(IdentificationHistory)
        .filter(IdentificationHistory.user_id == user_id)
        .order_by(IdentificationHistory.created_at.desc())
        .limit(validated.limit)
        .all()
    )

    return {
        "count": len(scans),
        "scans": [
            {
                "scan_id": s.id,
                "predicted_label": s.predicted_label,
                "scientific_name": s.scientific_name,
                "confidence": round(s.confidence, 4),
                "created_at": s.created_at.isoformat(),
            }
            for s in scans
        ],
    }


def tool_get_identification_details(db: Session, args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """Retrieve single scan detail strictly scoped to user_id."""
    try:
        validated = GetIdentificationDetailsArgs(**args)
    except ValidationError as err:
        return {"error": f"Invalid arguments for get_identification_details: {err}"}

    scan = db.query(IdentificationHistory).filter(IdentificationHistory.id == validated.scan_id).first()
    if not scan:
        return {"found": False, "error": "Scan record not found"}

    # Strict ownership enforcement
    if scan.user_id != user_id:
        return {"found": False, "error": "Unauthorized: Cannot access scan records belonging to another user"}

    return {
        "found": True,
        "scan_id": scan.id,
        "predicted_label": scan.predicted_label,
        "scientific_name": scan.scientific_name,
        "confidence": round(scan.confidence, 4),
        "top_predictions": scan.top_predictions,
        "created_at": scan.created_at.isoformat(),
    }


def tool_search_plant_pathology(db: Session, args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """Search verified FloraCure horticultural pathology guidance topics."""
    try:
        validated = SearchPlantPathologyArgs(**args)
    except ValidationError as err:
        return {"error": f"Invalid arguments for search_plant_pathology: {err}"}

    terms = [t for t in validated.query.lower().split() if len(t) >= 3]
    scored = []
    for topic in PLANT_PATHOLOGY_TOPICS:
        blob = " ".join(
            [
                topic["title"],
                topic["category"],
                topic["description"],
                " ".join(topic["plant_symptoms"]),
                " ".join(topic["possible_causes"]),
                " ".join(topic["disease_management_guidance"]),
                " ".join(topic["prevention_and_recovery"]),
                " ".join(topic["susceptible_herbs"]),
            ]
        ).lower()
        hits = sum(1 for term in terms if term in blob)
        if hits > 0:
            scored.append((hits, topic))

    scored.sort(key=lambda item: -item[0])
    matches = [item[1] for item in scored[:3]]
    return {
        "count": len(matches),
        "results": [
            {
                "id": t["id"],
                "source_citation": f"FLORACURE-PATHOLOGY:{t['id']}",
                "title": t["title"],
                "category": t["category"],
                "plant_symptoms": t["plant_symptoms"][:3],
                "possible_causes": t["possible_causes"][:3],
                "management_guidance": t["disease_management_guidance"][:3],
                "prevention": t["prevention_and_recovery"][:2],
            }
            for t in matches
        ],
    }


# ==============================================================================
# Tool Registry Declarations & Dispatcher
# ==============================================================================

BOTANICAL_TOOLS_REGISTRY: Dict[str, Dict[str, Any]] = {
    "search_herbs": {
        "function": tool_search_herbs,
        "schema": SearchHerbsArgs,
        "description": "Search the FloraCure 60-species verified botanical catalog by common name, scientific name, synonym, or family.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Herb name or botanical query"},
                "family": {"type": "string", "description": "Optional plant family filter"},
            },
            "required": ["query"],
        },
    },
    "get_herb_details": {
        "function": tool_get_herb_details,
        "schema": GetHerbDetailsArgs,
        "description": "Get detailed botanical profile, traditional uses, and preparations for a specific herb.",
        "parameters": {
            "type": "object",
            "properties": {
                "herb_id": {"type": "integer", "description": "Database ID of the herb"},
                "common_name": {"type": "string", "description": "Exact or partial common name of the herb"},
            },
        },
    },
    "get_herb_safety_information": {
        "function": tool_get_herb_safety_information,
        "schema": GetHerbSafetyArgs,
        "description": "Get safety precautions, potential toxicities, adverse effects, and contraindications for a medicinal plant.",
        "parameters": {
            "type": "object",
            "properties": {
                "herb_id": {"type": "integer", "description": "Database ID of the herb"},
                "common_name": {"type": "string", "description": "Common name of the herb"},
            },
        },
    },
    "get_identification_history": {
        "function": tool_get_identification_history,
        "schema": GetIdentificationHistoryArgs,
        "description": "Retrieve the current authenticated user's recent plant identification scan history.",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "Number of recent scans (1 to 10)", "default": 5},
            },
        },
    },
    "get_identification_details": {
        "function": tool_get_identification_details,
        "schema": GetIdentificationDetailsArgs,
        "description": "Retrieve detailed inference results and top-3 candidates for a specific scan ID owned by the user.",
        "parameters": {
            "type": "object",
            "properties": {
                "scan_id": {"type": "string", "description": "UUID of the scan record"},
            },
            "required": ["scan_id"],
        },
    },
    "search_plant_pathology": {
        "function": tool_search_plant_pathology,
        "schema": SearchPlantPathologyArgs,
        "description": "Search FloraCure's verified plant disease, pest, nutrient deficiency, and horticultural treatment guidance.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Plant disease or symptom query (e.g. powdery mildew, root rot, leaf spot)"},
            },
            "required": ["query"],
        },
    },
}


def execute_tool(tool_name: str, args: Dict[str, Any], db: Session, user_id: str) -> Dict[str, Any]:
    """Execute a registered safe tool with error containment."""
    if tool_name not in BOTANICAL_TOOLS_REGISTRY:
        return {"error": f"Tool '{tool_name}' is not in the safe botanical tool registry."}

    tool_def = BOTANICAL_TOOLS_REGISTRY[tool_name]
    try:
        result = tool_def["function"](db=db, args=args, user_id=user_id)
        return result
    except Exception as exc:
        return {"error": f"Tool execution error: {str(exc)}"}
