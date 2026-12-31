"""Pydantic schemas for Plant Identification and Scan History."""

from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class PredictionItem(BaseModel):
    class_id: int
    herb_name: str
    confidence: float
    herb_id: Optional[int] = None
    scientific_name: Optional[str] = None
    family: Optional[str] = None
    description: Optional[str] = None
    is_model_supported: bool = True


class DiseasePredictionItem(BaseModel):
    class_id: int
    disease_key: str
    display_name: str
    confidence: float
    is_healthy: bool = False
    severity_level: str = "unknown"
    guidance_topic_id: Optional[str] = None
    summary: Optional[str] = None


class HerbPredictionSummary(BaseModel):
    available: bool
    status: str  # "confident" | "uncertain" | "unavailable"
    confidence_threshold: float
    predicted_label: Optional[str] = None
    scientific_name: Optional[str] = None
    confidence: Optional[float] = None
    matched_herb_id: Optional[int] = None
    top_predictions: List[PredictionItem] = Field(default_factory=list)
    message: Optional[str] = None


class DiseasePredictionSummary(BaseModel):
    available: bool
    status: str  # "confident" | "uncertain" | "unavailable"
    confidence_threshold: float
    disease_key: Optional[str] = None
    display_name: Optional[str] = None
    confidence: Optional[float] = None
    is_healthy: Optional[bool] = None
    severity_level: Optional[str] = None
    guidance_topic_id: Optional[str] = None
    summary: Optional[str] = None
    top_predictions: List[DiseasePredictionItem] = Field(default_factory=list)
    message: Optional[str] = None


class IdentificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    scan_id: str
    image_url: str
    thumbnail_url: Optional[str] = None
    predicted_label: str
    scientific_name: Optional[str] = None
    confidence: float
    matched_herb_id: Optional[int] = None
    top_predictions: List[PredictionItem]
    herb_prediction: Optional[HerbPredictionSummary] = None
    disease_prediction: Optional[DiseasePredictionSummary] = None
    created_at: datetime


class IdentificationHistoryItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    predicted_label: str
    scientific_name: Optional[str] = None
    confidence: float
    image_path: str
    thumbnail_path: Optional[str] = None
    matched_herb_id: Optional[int] = None
    top_predictions: Any
    created_at: datetime


class IdentificationHistoryListResponse(BaseModel):
    items: List[IdentificationHistoryItemResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
