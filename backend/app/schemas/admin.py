"""Pydantic schemas for Admin Governance, Monitoring, and Safe Runtime Status."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class AdminStatsResponse(BaseModel):
    total_users: int
    active_users: int
    total_scans: int
    total_herbs: int
    model_supported_herbs: int
    regional_reference_herbs: int
    total_garden_plants: int
    total_submissions: int
    pending_submissions: int
    approved_submissions: int
    rejected_submissions: int


class AdminUserListItem(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    is_verified: bool
    scans_count: int
    garden_plants_count: int
    submissions_count: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AdminUserListResponse(BaseModel):
    items: List[AdminUserListItem]
    total: int
    page: int
    page_size: int


class AdminUserStatusUpdateRequest(BaseModel):
    is_active: bool


class AdminHerbUpdateRequest(BaseModel):
    description: Optional[str] = None
    traditional_uses: Optional[str] = None
    preparation_methods: Optional[str] = None
    safety_precautions: Optional[str] = None
    contraindications: Optional[str] = None
    synonyms: Optional[str] = None
    attribution: Optional[str] = None


class AdminActivityItem(BaseModel):
    event_type: str
    title: str
    detail: str
    status: str
    actor_email: Optional[str] = None
    timestamp: datetime


class AdminActivityListResponse(BaseModel):
    items: List[AdminActivityItem]
    total: int


class AdminSystemStatusResponse(BaseModel):
    database: Dict[str, object]
    table_counts: Dict[str, int]
    identification_service: Dict[str, object]
    assistant_service: Dict[str, object]
    dataset_inventory: Dict[str, object]
    safe_settings: Dict[str, object]


class KnowledgeEnrichRequest(BaseModel):
    source_type: str = Field(..., pattern="^(herb|pathology_topic|approved_submission|approved_document)$")
    source_ref: str = Field(..., min_length=1, max_length=120)
    raw_text: Optional[str] = Field(default=None, max_length=6000)
    title: Optional[str] = Field(default=None, max_length=200)
    publisher: Optional[str] = Field(default=None, max_length=200)
    match_terms: Optional[List[str]] = None
    preferred_provider: str = Field(default="auto", pattern="^(auto|gemini|ollama|deterministic)$")


class KnowledgeReviewRequest(BaseModel):
    decision: str = Field(..., pattern="^(approved|rejected)$")
    review_notes: Optional[str] = Field(default=None, max_length=500)
    edited_passage: Optional[str] = Field(default=None, max_length=2000)


class BackgroundTrainingStartRequest(BaseModel):
    target: str = Field(..., pattern="^(disease|herb)$")
    epochs: int = Field(default=3, ge=1, le=25)
    batch_size: int = Field(default=32, ge=4, le=64)
    learning_rate: float = Field(default=0.0004, gt=0.0, le=0.05)
    dataset_tier: str = Field(default="commercial", pattern="^(commercial|research_all|cc0_disease)$")


class BackgroundTrainingPromoteRequest(BaseModel):
    force: bool = False


class BackgroundTrainingRollbackRequest(BaseModel):
    backup_name: Optional[str] = None

