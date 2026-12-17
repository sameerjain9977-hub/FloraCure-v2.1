"""FloraCure – Google Gemini API Provider"""

import logging
from typing import Any, Dict, List, Optional
import httpx

from backend.app.agent.providers.base import BaseAIProvider, ProviderResponse, ToolCall
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

GEMINI_API_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class GeminiProvider(BaseAIProvider):
    """Integrates Google Gemini models using direct REST API requests."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        timeout: Optional[int] = None,
    ):
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.model = model_name or settings.GEMINI_MODEL
        self.timeout = timeout or settings.AI_REQUEST_TIMEOUT_SECONDS

    @property
    def name(self) -> str:
        return "gemini"

    def is_available(self) -> bool:
        """Check if Gemini API key is configured."""
        return bool(self.api_key and self.api_key.strip())

    def generate(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system_prompt: Optional[str] = None,
    ) -> ProviderResponse:
        if not self.is_available():
            raise RuntimeError("Gemini API key is not configured in backend environment.")

        url = GEMINI_API_ENDPOINT.format(model=self.model)
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }

        # Convert standard chat messages into Gemini contents format
        contents = []
        for m in messages:
            role = "model" if m["role"] == "assistant" else "user"
            contents.append({
                "role": role,
                "parts": [{"text": m["content"]}],
            })

        payload: Dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": 0.2,
                "topP": 0.95,
                "maxOutputTokens": 1024,
            },
        }

        if system_prompt:
            payload["systemInstruction"] = {
                "parts": [{"text": system_prompt}],
            }

        # Add function declarations if tools are provided
        if tools:
            declarations = []
            for t in tools:
                declarations.append({
                    "name": t.get("name"),
                    "description": t.get("description", ""),
                    "parameters": t.get("parameters", {}),
                })
            payload["tools"] = [{"functionDeclarations": declarations}]

        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(url, headers=headers, json=payload)

                if resp.status_code == 429:
                    raise RuntimeError("Gemini API rate limit exceeded (HTTP 429).")
                if resp.status_code != 200:
                    raise RuntimeError(f"Gemini API returned error HTTP {resp.status_code}: {resp.text}")

                data = resp.json()
                candidates = data.get("candidates", [])
                if not candidates:
                    return ProviderResponse(
                        content="I could not generate a response at this time.",
                        provider_name="gemini",
                    )

                first_candidate = candidates[0]
                content_obj = first_candidate.get("content", {})
                parts = content_obj.get("parts", [])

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

        except Exception as exc:
            logger.warning("Gemini API provider execution failed: %s", exc)
            raise RuntimeError(f"Gemini API request failed: {str(exc)}") from exc
