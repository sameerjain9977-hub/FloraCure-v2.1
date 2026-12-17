from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class PlantGuidanceHerb(BaseModel):
    id: int
    common_name: str
    scientific_name: Optional[str] = None
    family: Optional[str] = None
    cultivation_notes: Optional[str] = None
    susceptibility_context: str
    default_image: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class PlantDiseaseTopicResponse(BaseModel):
    id: str
    title: str
    category: str  # Fungal, Soil-Borne, Pests, Nutrient Deficiency, Environmental
    description: str
    plant_symptoms: List[str]
    possible_causes: List[str]
    disease_management_guidance: List[str]
    prevention_and_recovery: List[str]
    relevant_herbs: List[PlantGuidanceHerb]
    diagnostic_disclaimer: str


class PlantGuidanceSearchResponse(BaseModel):
    query: str
    total_matches: int
    disclaimer: str
    results: List[PlantDiseaseTopicResponse]
