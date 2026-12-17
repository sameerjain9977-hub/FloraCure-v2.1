"""Pydantic schemas for Admin Governance, Monitoring, and Safe Runtime Status."""

from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr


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
