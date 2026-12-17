"""Pydantic schemas for Herb Submissions and Admin Reviews."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class HerbSubmissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    proposed_name: str
    scientific_name: Optional[str] = None
    image_path: str
    user_notes: Optional[str] = None
    status: str
    admin_feedback: Optional[str] = None
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime


class HerbSubmissionReviewRequest(BaseModel):
    status: str = Field(..., pattern="^(approved|rejected)$", description="Review status ('approved' or 'rejected')")
    admin_feedback: Optional[str] = Field(default=None, max_length=1000, description="Feedback or rejection reason")


class HerbSubmissionListResponse(BaseModel):
    items: List[HerbSubmissionResponse]
    total: int
