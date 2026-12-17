"""Pydantic schemas for Botanical Chat Sessions and Messages."""

from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class ChatMessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=4000, description="User question or message")
    preferred_provider: Optional[str] = Field(default=None, description="Optional provider preference ('auto', 'gemini', 'ollama', 'fallback')")


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    sender: str  # 'user', 'assistant', 'system'
    content: str
    tool_invocations: Optional[Any] = None
    created_at: datetime


class ChatSessionCreate(BaseModel):
    title: Optional[str] = Field(default="New Botanical Consultation", max_length=200)
    preferred_provider: Optional[str] = Field(default=None, description="Optional default provider for this session")


class ChatSessionSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    provider_used: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class ChatSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    provider_used: str
    created_at: datetime
    updated_at: datetime
    messages: List[ChatMessageResponse] = []


class ChatSessionListResponse(BaseModel):
    items: List[ChatSessionSummaryResponse]
    total: int


class ChatStatusResponse(BaseModel):
    active_provider: str
    configured_provider: str
    gemini_available: bool
    ollama_available: bool
    fallback_available: bool = True
