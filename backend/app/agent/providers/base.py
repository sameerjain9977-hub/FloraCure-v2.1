"""FloraCure – Base AI Provider Interface"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ToolCall(BaseModel):
    tool_name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)


class ProviderResponse(BaseModel):
    content: str
    tool_calls: List[ToolCall] = Field(default_factory=list)
    provider_name: str
    finish_reason: str = "stop"


class BaseAIProvider(ABC):
    """Abstract interface for all AI language model providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Name of the provider (e.g. 'gemini', 'ollama', 'fallback')."""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if provider is configured and available."""
        pass

    @abstractmethod
    def generate(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system_prompt: Optional[str] = None,
    ) -> ProviderResponse:
        """Generate response from language model with optional tool declarations."""
        pass
