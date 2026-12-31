"""FloraCure – Local Ollama AI Provider
Provides authentic integration with local Ollama instances (e.g. Llama 3, Mistral),
detects uninstalled models, and handles connection timeouts gracefully.
"""

import logging
import re
from typing import Any, Dict, List, Optional, Tuple
import httpx

from backend.app.agent.providers.base import BaseAIProvider, ProviderResponse, ToolCall
from backend.app.core.config import settings

logger = logging.getLogger(__name__)


class OllamaProvider(BaseAIProvider):
    """Integrates local Ollama models via standard HTTP REST API."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model_name: Optional[str] = None,
        timeout: Optional[int] = None,
    ):
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self.model = model_name or settings.OLLAMA_MODEL
        self.timeout = timeout or settings.AI_REQUEST_TIMEOUT_SECONDS

    @property
    def name(self) -> str:
        return "ollama"

    def check_status(self) -> Tuple[bool, Optional[str]]:
        """
        Comprehensive check:
        1. Is Ollama server reachable?
        2. Is the configured model downloaded/installed?
        """
        try:
            with httpx.Client(timeout=2.0) as client:
                resp = client.get(f"{self.base_url}/api/tags")
                if resp.status_code != 200:
                    return False, f"Ollama returned HTTP status {resp.status_code}"

                data = resp.json()
                models = data.get("models", [])
                installed_names = [m.get("name", "") for m in models]

                target = self.model.strip().lower()
                target_name, separator, target_tag = target.partition(":")
                matched = any(
                    (installed.strip().lower() == target)
                    or (not separator and installed.strip().lower().split(":", 1)[0] == target_name)
                    for installed in installed_names
                )

                if not matched and installed_names:
                    return False, (
                        f"Ollama server is running, but model '{self.model}' is not installed. "
                        f"Installed models: {installed_names}. Run: `ollama pull {self.model}`"
                    )

                return True, None
        except httpx.ConnectError:
            return False, f"Ollama local service is not reachable at {self.base_url}. Is `ollama serve` running?"
        except httpx.TimeoutException:
            return False, f"Connection to Ollama at {self.base_url} timed out."
        except Exception as exc:
            return False, f"Ollama check failed: {str(exc)}"

    def is_available(self) -> bool:
        """Quick boolean check for provider availability."""
        is_ok, _ = self.check_status()
        return is_ok

    def generate(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system_prompt: Optional[str] = None,
    ) -> ProviderResponse:
        is_ok, err_msg = self.check_status()
        if not is_ok:
            raise RuntimeError(f"Ollama provider unavailable: {err_msg}")

        formatted_messages = []
        if system_prompt:
            formatted_messages.append({"role": "system", "content": system_prompt})

        for m in messages:
            role = m.get("role", "user")
            if role == "tool":
                formatted_messages.append({
                    "role": "tool",
                    "content": m.get("content", ""),
                })
            else:
                formatted_messages.append({"role": role, "content": m.get("content", "")})

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": formatted_messages,
            "stream": False,
            "options": {
                "temperature": 0.1,
                "top_p": 0.9,
                "seed": 42,
                "num_predict": 512,
            },
            "think": False,
        }

        # Declare tools in Ollama function calling format
        if tools:
            ollama_tools = []
            for t in tools:
                ollama_tools.append({
                    "type": "function",
                    "function": {
                        "name": t.get("name"),
                        "description": t.get("description", ""),
                        "parameters": t.get("parameters", {}),
                    },
                })
            payload["tools"] = ollama_tools

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                )
                if response.status_code == 404:
                    raise RuntimeError(f"Model '{self.model}' not found in Ollama. Pull it with `ollama pull {self.model}`.")
                if response.status_code != 200:
                    raise RuntimeError(f"Ollama API returned HTTP {response.status_code}: {response.text}")

                data = response.json()
                msg = data.get("message", {})
                content = _strip_internal_thinking(msg.get("content", ""))

                # Parse tool calls
                tool_calls: List[ToolCall] = []
                for tc in msg.get("tool_calls", []):
                    fn = tc.get("function", {})
                    if fn.get("name"):
                        tool_calls.append(
                            ToolCall(
                                tool_name=fn["name"],
                                arguments=fn.get("arguments", {}),
                            )
                        )

                return ProviderResponse(
                    content=content,
                    tool_calls=tool_calls,
                    provider_name="ollama",
                    finish_reason="tool_calls" if tool_calls else "stop",
                )

        except httpx.TimeoutException as exc:
            logger.warning("Ollama request timed out after %ss", self.timeout)
            raise RuntimeError(f"Ollama request timed out after {self.timeout} seconds.") from exc
        except Exception as exc:
            logger.warning("Ollama generation failed: %s", exc)
            raise RuntimeError(f"Ollama provider error: {str(exc)}") from exc


def _strip_internal_thinking(content: Any) -> str:
    """Return only user-facing text, even if a model leaks think-tag content."""
    text = content if isinstance(content, str) else ""
    text = re.sub(r"<think>.*?</think\s*>", "", text, flags=re.IGNORECASE | re.DOTALL)
    open_tag = re.search(r"<think\s*>", text, flags=re.IGNORECASE)
    if open_tag:
        text = text[:open_tag.start()]
    text = re.sub(r"</?think\s*>", "", text, flags=re.IGNORECASE)
    return text.strip()
