"""Pydantic schemas for Herb Catalog."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class HerbImageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    image_url: str
    thumbnail_url: Optional[str] = None
    caption: Optional[str] = None
    attribution: Optional[str] = None
    is_primary: bool = False


class HerbResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    common_name: str
    scientific_name: Optional[str] = None
    family: Optional[str] = None
    description: Optional[str] = None
    traditional_uses: Optional[str] = None
    preparation_methods: Optional[str] = None
    safety_precautions: Optional[str] = None
    contraindications: Optional[str] = None
    gbif_taxon_key: Optional[str] = None
    inaturalist_taxon_id: Optional[str] = None
    dimpsar_class_id: Optional[int] = None
    dataset_label: Optional[str] = None
    synonyms: Optional[str] = None
    verification_status: str
    dataset_sources: Optional[str] = None
    attribution: Optional[str] = None
    is_model_supported: bool
    images: List[HerbImageResponse] = []
    created_at: datetime
    updated_at: datetime


class HerbSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    common_name: str
    scientific_name: Optional[str] = None
    family: Optional[str] = None
    description: Optional[str] = None
    dimpsar_class_id: Optional[int] = None
    is_model_supported: bool
    verification_status: str
    dataset_sources: Optional[str] = None
    primary_image_url: Optional[str] = None


class HerbListResponse(BaseModel):
    items: List[HerbResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class HerbFamilyCount(BaseModel):
    family: str
    count: int
