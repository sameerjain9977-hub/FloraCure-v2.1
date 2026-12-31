"""Pydantic schemas for Botanical Chat Sessions, Messages, Quota Telemetry & Citations."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator


class ChatMessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=4000, description="User question or message")
    preferred_provider: Optional[str] = Field(
        default=None,
        description="Optional provider preference ('auto', 'gemini', 'ollama', 'rag', 'fallback')",
    )


class ChatCitationItem(BaseModel):
    citation_id: str
    source_id: str
    passage_id: str
    title: str
    publisher: str
    url: str
    excerpt: str = ""
    score: Optional[float] = None


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    sender: str  # 'user', 'assistant', 'system'
    content: str
    tool_invocations: Optional[List[Any]] = None
    provider_used: Optional[str] = None
    citations: List[ChatCitationItem] = Field(default_factory=list)
    created_at: datetime

    @model_validator(mode="before")
    @classmethod
    def unpack_telemetry_metadata(cls, data: Any) -> Any:
        """Safely unpack stored __meta wrapper inside tool_invocations without DB migration."""
        if isinstance(data, dict):
            raw_tools = data.get("tool_invocations")
            obj_dict = dict(data)
        else:
            raw_tools = getattr(data, "tool_invocations", None)
            obj_dict = {
                "id": getattr(data, "id"),
                "session_id": getattr(data, "session_id"),
                "sender": getattr(data, "sender"),
                "content": getattr(data, "content"),
                "tool_invocations": raw_tools,
                "provider_used": getattr(data, "provider_used", None),
                "citations": getattr(data, "citations", []),
                "created_at": getattr(data, "created_at"),
            }

        if isinstance(raw_tools, dict) and "__meta" in raw_tools:
            meta = raw_tools.get("__meta") or {}
            obj_dict["tool_invocations"] = raw_tools.get("tools") or None
            if not obj_dict.get("provider_used"):
                obj_dict["provider_used"] = meta.get("provider_used")
            if not obj_dict.get("citations"):
                obj_dict["citations"] = meta.get("citations") or []
        return obj_dict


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
    gemini_quota: Dict[str, Any] = Field(default_factory=dict)
    rag_stats: Dict[str, int] = Field(default_factory=dict)
