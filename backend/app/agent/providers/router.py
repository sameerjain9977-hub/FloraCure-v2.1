"""FloraCure – AI Provider Router
Handles Gemini free-tier routing with quota guardrails, Ollama fallback, and offline RAG/DB fallback.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from backend.app.agent.providers.base import ProviderResponse
from backend.app.agent.providers.fallback import DeterministicFallbackProvider
from backend.app.agent.providers.gemini import GeminiProvider, GeminiQuotaExceededError
from backend.app.agent.providers.ollama import OllamaProvider
from backend.app.agent.providers.quota import get_quota_tracker, sanitize_error_message
from backend.app.core.config import settings

logger = logging.getLogger(__name__)


class AIProviderRouter:
    """Dispatches generation requests: Gemini (free tier) -> Ollama -> Local RAG/DB Fallback."""

    def __init__(self, db: Optional[Session] = None):
        self.gemini = GeminiProvider()
        self.ollama = OllamaProvider()
        self.fallback = DeterministicFallbackProvider(db=db)

    def get_active_provider_name(self, preferred_provider: Optional[str] = None) -> str:
        choice = (preferred_provider or settings.AI_PROVIDER).lower().strip()

        if choice == "gemini":
            if self.gemini.is_available():
                return "gemini"
            if settings.AI_PROVIDER.lower().strip() == "fallback":
                return "fallback"
            return "ollama" if self.ollama.is_available() else "fallback"
        if choice == "ollama":
            return "ollama" if self.ollama.is_available() else "fallback"
        if choice in ("fallback", "rag"):
            return choice

        # 'auto': Gemini (free-tier quota available) -> Ollama -> Local Fallback
        if self.gemini.is_available():
            return "gemini"
        if self.ollama.is_available():
            return "ollama"
        return "fallback"

    def _run_ollama_or_fallback(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]],
        system_prompt: Optional[str],
        notice_prefix: str = "",
        reason: Optional[str] = None,
    ) -> ProviderResponse:
        tracker = get_quota_tracker()
        if self.ollama.is_available():
            try:
                resp = self.ollama.generate(messages, tools=tools, system_prompt=system_prompt)
                tracker.record_provider_use("ollama", fallback_reason=reason)
                return resp
            except Exception as err:
                reason = sanitize_error_message(str(err))
                logger.warning("Ollama fallback failed (%s). Using offline engine.", reason)

        fb_resp = self.fallback.generate(messages, tools=tools, system_prompt=system_prompt)
        tracker.record_provider_use("fallback", fallback_reason=reason)
        if notice_prefix:
            fb_resp.content = notice_prefix + fb_resp.content
        return fb_resp

    def generate(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system_prompt: Optional[str] = None,
        preferred_provider: Optional[str] = None,
    ) -> ProviderResponse:
        tracker = get_quota_tracker()
        choice = (preferred_provider or settings.AI_PROVIDER).lower().strip()
        active_name = self.get_active_provider_name(preferred_provider=choice)
        logger.info("AI Provider Router selected: %s (preference was: %s)", active_name, choice)

        fallback_notice = ""
        if choice == "gemini" and active_name != "gemini":
            why = self.gemini.availability_reason() or "not configured or quota-limited"
            fallback_notice = (
                f"> *Note: Selected AI provider 'gemini' is currently unavailable ({why}). "
                f"Serving response via {active_name}.*\n\n"
            )
        elif choice == "ollama" and active_name != "ollama":
            fallback_notice = (
                "> *Note: Selected AI provider 'ollama' is currently unavailable. "
                "Serving response from FloraCure's verified botanical database engine.*\n\n"
            )

        # 1. Gemini (free-tier enforced)
        if active_name == "gemini":
            try:
                resp = self.gemini.generate(messages, tools=tools, system_prompt=system_prompt)
                tracker.record_provider_use("gemini")
                return resp
            except GeminiQuotaExceededError as exc:
                reason = sanitize_error_message(str(exc))
                logger.warning("Gemini quota guard triggered (%s); falling back.", reason)
                notice = (
                    "> *Note: Gemini free-tier quota limit reached; switched to FloraCure local fallback engine.*\n\n"
                )
                return self._run_ollama_or_fallback(
                    messages, tools, system_prompt, notice_prefix=notice, reason=reason
                )
            except Exception as exc:
                reason = sanitize_error_message(str(exc))
                logger.warning("Gemini failed (%s). Attempting fallback provider...", reason)
                notice = (
                    "> *Note: Cloud AI service experienced a connection issue. "
                    "Response served from verified botanical records.*\n\n"
                )
                return self._run_ollama_or_fallback(
                    messages, tools, system_prompt, notice_prefix=notice, reason=reason
                )

        # 2. Ollama (local LLM)
        if active_name == "ollama":
            try:
                resp = self.ollama.generate(messages, tools=tools, system_prompt=system_prompt)
                tracker.record_provider_use("ollama", fallback_reason=fallback_notice or None)
                if fallback_notice and resp.content and not resp.tool_calls:
                    resp.content = fallback_notice + resp.content
                return resp
            except Exception as exc:
                reason = sanitize_error_message(str(exc))
                logger.warning("Ollama failed (%s). Falling back to deterministic engine...", reason)
                fb_resp = self.fallback.generate(messages, tools=tools, system_prompt=system_prompt)
                tracker.record_provider_use("fallback", fallback_reason=reason)
                fb_resp.content = fallback_notice + (
                    "> *Note: Local Ollama service is unavailable. "
                    "Response served from verified botanical records.*\n\n" + fb_resp.content
                )
                return fb_resp

        # 3. Deterministic local DB / offline RAG fallback
        fb_resp = self.fallback.generate(messages, tools=tools, system_prompt=system_prompt)
        tracker.record_provider_use("fallback")
        if fallback_notice:
            fb_resp.content = fallback_notice + fb_resp.content
        return fb_resp
