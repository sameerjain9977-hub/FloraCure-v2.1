"""Pydantic schemas for Plant Identification and Scan History."""

from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel, ConfigDict


class PredictionItem(BaseModel):
    class_id: int
    herb_name: str
    confidence: float
    herb_id: Optional[int] = None
    scientific_name: Optional[str] = None
    family: Optional[str] = None
    description: Optional[str] = None
    is_model_supported: bool = True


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
