"""FloraCure – AI Provider Router
Handles explicit provider selection, health checks, and informed fallback chains.
"""

import logging
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from backend.app.agent.providers.base import BaseAIProvider, ProviderResponse
from backend.app.agent.providers.fallback import DeterministicFallbackProvider
from backend.app.agent.providers.gemini import GeminiProvider
from backend.app.agent.providers.ollama import OllamaProvider
from backend.app.core.config import settings

logger = logging.getLogger(__name__)


class AIProviderRouter:
    """Dispatches generation requests to configured AI providers with automatic fallback."""

    def __init__(self, db: Optional[Session] = None):
        self.gemini = GeminiProvider()
        self.ollama = OllamaProvider()
        self.fallback = DeterministicFallbackProvider(db=db)

    def get_active_provider_name(self, preferred_provider: Optional[str] = None) -> str:
        """Determines the active provider based on request preference, configuration, and availability."""
        choice = (preferred_provider or settings.AI_PROVIDER).lower().strip()

        if choice == "gemini":
            return "gemini" if self.gemini.is_available() else "fallback"
        elif choice == "ollama":
            return "ollama" if self.ollama.is_available() else "fallback"
        elif choice == "fallback":
            return "fallback"

        # "auto" mode: preference is Gemini -> Ollama -> Fallback
        if self.gemini.is_available():
            return "gemini"
        if self.ollama.is_available():
            return "ollama"
        return "fallback"

    def generate(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system_prompt: Optional[str] = None,
        preferred_provider: Optional[str] = None,
    ) -> ProviderResponse:
        choice = (preferred_provider or settings.AI_PROVIDER).lower().strip()
        active_name = self.get_active_provider_name(preferred_provider=choice)
        logger.info("AI Provider Router selected: %s (preference was: %s)", active_name, choice)

        fallback_notice = ""
        if choice in ("gemini", "ollama") and active_name != choice:
            fallback_notice = (
                f"> *Note: Selected AI provider '{choice}' is currently unavailable. "
                "Serving response from FloraCure's verified botanical database engine.*\n\n"
            )

        # 1. Try Gemini if active
        if active_name == "gemini":
            try:
                return self.gemini.generate(messages, tools=tools, system_prompt=system_prompt)
            except Exception as exc:
                logger.warning("Gemini failed (%s). Attempting fallback provider...", exc)
                if self.ollama.is_available():
                    try:
                        return self.ollama.generate(messages, tools=tools, system_prompt=system_prompt)
                    except Exception as err:
                        logger.warning("Ollama fallback failed (%s). Falling back to deterministic engine...", err)
                fb_resp = self.fallback.generate(messages, tools=tools, system_prompt=system_prompt)
                fb_resp.content = (
                    "> *Note: Cloud AI service experienced a connection issue. "
                    "Response served from verified botanical records.*\n\n" + fb_resp.content
                )
                return fb_resp

        # 2. Try Ollama if active
        if active_name == "ollama":
            try:
                return self.ollama.generate(messages, tools=tools, system_prompt=system_prompt)
            except Exception as exc:
                logger.warning("Ollama failed (%s). Falling back to deterministic engine...", exc)
                fb_resp = self.fallback.generate(messages, tools=tools, system_prompt=system_prompt)
                fb_resp.content = (
                    "> *Note: Local Ollama service is unavailable. "
                    "Response served from verified botanical records.*\n\n" + fb_resp.content
                )
                return fb_resp

        # 3. Deterministic local database fallback
        fb_resp = self.fallback.generate(messages, tools=tools, system_prompt=system_prompt)
        if fallback_notice:
            fb_resp.content = fallback_notice + fb_resp.content
        return fb_resp
