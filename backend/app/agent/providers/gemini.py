"""FloraCure – Google Gemini API Free-Tier Provider."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import httpx

from backend.app.agent.providers.base import BaseAIProvider, ProviderResponse, ToolCall
from backend.app.agent.providers.quota import get_quota_tracker, sanitize_error_message
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

GEMINI_API_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class GeminiQuotaExceededError(RuntimeError):
    """Raised when the configured Gemini free-tier RPM/RPD limit or 429 cooldown is hit."""


class GeminiProvider(BaseAIProvider):
    """Integrates Google Gemini free-tier REST API with strict quota and key protection."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        timeout: Optional[int] = None,
    ):
        self.api_key = api_key if api_key is not None else settings.GEMINI_API_KEY
        self.model = model_name or settings.GEMINI_MODEL
        self.timeout = timeout or settings.AI_REQUEST_TIMEOUT_SECONDS

    @property
    def name(self) -> str:
        return "gemini"

    def is_available(self) -> bool:
        """Check whether Gemini API key is set AND within free-tier quota limits."""
        ok, _ = get_quota_tracker().can_use_gemini(self.api_key)
        return ok

    def availability_reason(self) -> Optional[str]:
        _, reason = get_quota_tracker().can_use_gemini(self.api_key)
        return reason

    def generate(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system_prompt: Optional[str] = None,
    ) -> ProviderResponse:
        tracker = get_quota_tracker()
        allowed, reason = tracker.try_consume_gemini_slot(self.api_key)
        if not allowed:
            raise GeminiQuotaExceededError(reason or "Gemini free-tier quota unavailable.")

        url = GEMINI_API_ENDPOINT.format(model=self.model)
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": str(self.api_key),
        }

        contents = []
        for m in messages:
            msg_role = m.get("role", "user")
            if msg_role == "assistant":
                role = "model"
                text = m.get("content", "")
            elif msg_role == "tool":
                role = "user"
                tool_name = m.get("name", "tool")
                text = f"Verified FloraCure tool result ({tool_name}): {m.get('content', '')}"
            else:
                role = "user"
                text = m.get("content", "")
            contents.append({"role": role, "parts": [{"text": text}]})

        payload: Dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": 0.15,
                "topP": 0.9,
                "maxOutputTokens": 1024,
            },
        }

        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}

        if tools:
            declarations = [
                {
                    "name": t.get("name"),
                    "description": t.get("description", ""),
                    "parameters": t.get("parameters", {}),
                }
                for t in tools
            ]
            payload["tools"] = [{"functionDeclarations": declarations}]

        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(url, headers=headers, json=payload)

                if resp.status_code == 429 or "RESOURCE_EXHAUSTED" in getattr(resp, "text", ""):
                    err_msg = f"Gemini free-tier rate/quota limit reached (HTTP {resp.status_code})."
                    tracker.record_gemini_rate_limit(err_msg)
                    raise GeminiQuotaExceededError(err_msg)

                if resp.status_code != 200:
                    err_msg = sanitize_error_message(
                        f"Gemini API returned HTTP {resp.status_code}: {getattr(resp, 'text', '')}"
                    )
                    tracker.record_gemini_error(err_msg)
                    raise RuntimeError(err_msg)

                data = resp.json()
                candidates = data.get("candidates", [])
                if not candidates:
                    return ProviderResponse(
                        content="",
                        provider_name="gemini",
                    )

                parts = candidates[0].get("content", {}).get("parts", [])
                text_content = ""
                tool_calls: List[ToolCall] = []

                for part in parts:
                    if "text" in part:
                        text_content += part["text"]
                    elif "functionCall" in part:
                        fn = part["functionCall"]
                        tool_calls.append(
                            ToolCall(
                                tool_name=fn.get("name", ""),
                                arguments=fn.get("args", {}),
                            )
                        )

                return ProviderResponse(
                    content=text_content,
                    tool_calls=tool_calls,
                    provider_name="gemini",
                    finish_reason="tool_calls" if tool_calls else "stop",
                )

        except GeminiQuotaExceededError:
            raise
        except Exception as exc:
            clean = sanitize_error_message(str(exc))
            tracker.record_gemini_error(clean)
            logger.warning("Gemini API provider execution failed: %s", clean)
            raise RuntimeError(f"Gemini API request failed: {clean}") from exc
