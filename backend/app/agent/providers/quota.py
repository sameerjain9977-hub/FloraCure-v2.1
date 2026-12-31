"""Thread-safe free-tier AI quota & provider telemetry tracker for FloraCure v2.1.

Guarantees that Google Gemini calls stay strictly within configured free-tier
RPM and RPD budgets and triggers immediate cooldown on HTTP 429 / quota errors.
Never stores or logs API keys.
"""

from __future__ import annotations

import json
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from backend.app.core.config import settings

_PROJECT_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_STATE_PATH = _PROJECT_ROOT / "logs/ai_quota_state.json"

_KEY_REDACTION_RE = re.compile(r"(AIza[0-9A-Za-z_-]{10,}|key=[A-Za-z0-9_-]{10,})")


def sanitize_error_message(message: str) -> str:
    """Strip any API key-like tokens from diagnostic messages."""
    if not message:
        return ""
    text = _KEY_REDACTION_RE.sub("[REDACTED]", str(message))
    if settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.strip():
        text = text.replace(settings.GEMINI_API_KEY.strip(), "[REDACTED]")
    return text[:320]


class AIQuotaTracker:
    """Persistent file-backed tracker for free-tier Gemini limits and provider usage."""

    def __init__(self, state_path: Optional[Path] = None) -> None:
        self._lock = threading.Lock()
        self._state_path = (state_path or DEFAULT_STATE_PATH).resolve()
        self._state: Dict[str, Any] = self._load_state()

    def _today_utc(self) -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")

    def _default_state(self) -> Dict[str, Any]:
        return {
            "utc_date": self._today_utc(),
            "gemini_requests_today": 0,
            "rpm_timestamps": [],
            "cooldown_until": 0.0,
            "quota_exhausted_events": 0,
            "last_gemini_error": None,
            "last_fallback_reason": None,
            "last_provider_used": "fallback",
            "provider_counts": {
                "gemini": 0,
                "ollama": 0,
                "rag": 0,
                "fallback": 0,
                "guardrails": 0,
            },
        }

    def _load_state(self) -> Dict[str, Any]:
        if self._state_path.is_file():
            try:
                loaded = json.loads(self._state_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    base = self._default_state()
                    base.update(loaded)
                    if isinstance(loaded.get("provider_counts"), dict):
                        counts = self._default_state()["provider_counts"]
                        counts.update(loaded["provider_counts"])
                        base["provider_counts"] = counts
                    return base
            except Exception:
                pass
        return self._default_state()

    def _save_state_unlocked(self) -> None:
        try:
            self._state_path.parent.mkdir(parents=True, exist_ok=True)
            self._state_path.write_text(json.dumps(self._state, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _roll_windows_unlocked(self, now: Optional[float] = None) -> None:
        ts = now if now is not None else time.time()
        today = self._today_utc()
        if self._state.get("utc_date") != today:
            self._state["utc_date"] = today
            self._state["gemini_requests_today"] = 0
            self._state["cooldown_until"] = 0.0
        cutoff = ts - 60.0
        self._state["rpm_timestamps"] = [
            float(t) for t in self._state.get("rpm_timestamps", []) if float(t) >= cutoff
        ]

    def can_use_gemini(self, api_key: Optional[str]) -> Tuple[bool, Optional[str]]:
        if not api_key or not api_key.strip():
            return False, "Gemini API key is not configured."

        with self._lock:
            now = time.time()
            self._roll_windows_unlocked(now)

            cooldown_until = float(self._state.get("cooldown_until") or 0.0)
            if cooldown_until > now:
                remaining = int(cooldown_until - now) + 1
                return False, f"Gemini free-tier cooldown active ({remaining}s remaining after rate limit)."

            if settings.GEMINI_FREE_TIER_ONLY:
                daily_limit = max(1, int(settings.GEMINI_MAX_RPD))
                rpm_limit = max(1, int(settings.GEMINI_MAX_RPM))
                if int(self._state.get("gemini_requests_today", 0)) >= daily_limit:
                    return False, f"Daily free-tier Gemini limit ({daily_limit} RPD) reached."
                if len(self._state.get("rpm_timestamps", [])) >= rpm_limit:
                    return False, f"Per-minute free-tier Gemini limit ({rpm_limit} RPM) reached."

            return True, None

    def try_consume_gemini_slot(self, api_key: Optional[str]) -> Tuple[bool, Optional[str]]:
        if not api_key or not api_key.strip():
            return False, "Gemini API key is not configured."

        with self._lock:
            now = time.time()
            self._roll_windows_unlocked(now)

            cooldown_until = float(self._state.get("cooldown_until") or 0.0)
            if cooldown_until > now:
                remaining = int(cooldown_until - now) + 1
                return False, f"Gemini free-tier cooldown active ({remaining}s remaining)."

            if settings.GEMINI_FREE_TIER_ONLY:
                daily_limit = max(1, int(settings.GEMINI_MAX_RPD))
                rpm_limit = max(1, int(settings.GEMINI_MAX_RPM))
                if int(self._state.get("gemini_requests_today", 0)) >= daily_limit:
                    self._state["quota_exhausted_events"] = int(self._state.get("quota_exhausted_events", 0)) + 1
                    self._state["last_fallback_reason"] = f"Daily free-tier limit ({daily_limit} RPD) reached"
                    self._save_state_unlocked()
                    return False, self._state["last_fallback_reason"]
                if len(self._state.get("rpm_timestamps", [])) >= rpm_limit:
                    self._state["quota_exhausted_events"] = int(self._state.get("quota_exhausted_events", 0)) + 1
                    self._state["last_fallback_reason"] = f"RPM free-tier limit ({rpm_limit} RPM) reached"
                    self._save_state_unlocked()
                    return False, self._state["last_fallback_reason"]

            self._state["gemini_requests_today"] = int(self._state.get("gemini_requests_today", 0)) + 1
            self._state["rpm_timestamps"].append(now)
            self._save_state_unlocked()
            return True, None

    def record_gemini_rate_limit(self, reason: str = "HTTP 429 quota/rate limit") -> None:
        with self._lock:
            now = time.time()
            self._roll_windows_unlocked(now)
            cooldown = max(10, int(settings.GEMINI_COOLDOWN_SECONDS_ON_429))
            self._state["cooldown_until"] = now + cooldown
            self._state["quota_exhausted_events"] = int(self._state.get("quota_exhausted_events", 0)) + 1
            clean_reason = sanitize_error_message(reason)
            self._state["last_gemini_error"] = clean_reason
            self._state["last_fallback_reason"] = clean_reason
            self._save_state_unlocked()

    def record_gemini_error(self, reason: str) -> None:
        with self._lock:
            clean_reason = sanitize_error_message(reason)
            self._state["last_gemini_error"] = clean_reason
            self._state["last_fallback_reason"] = clean_reason
            self._save_state_unlocked()

    def record_provider_use(self, provider_name: str, fallback_reason: Optional[str] = None) -> None:
        with self._lock:
            self._roll_windows_unlocked()
            key = (provider_name or "fallback").lower()
            if key == "rag_insufficient_evidence":
                key = "rag"
            counts = self._state.setdefault("provider_counts", {})
            counts[key] = int(counts.get(key, 0)) + 1
            self._state["last_provider_used"] = key
            if fallback_reason:
                self._state["last_fallback_reason"] = sanitize_error_message(fallback_reason)
            self._save_state_unlocked()

    def get_snapshot(self, api_key: Optional[str] = None) -> Dict[str, Any]:
        with self._lock:
            now = time.time()
            self._roll_windows_unlocked(now)
            cooldown_until = float(self._state.get("cooldown_until") or 0.0)
            cooldown_rem = max(0, int(cooldown_until - now))
            key_configured = bool(api_key and api_key.strip())
            daily_limit = max(1, int(settings.GEMINI_MAX_RPD))
            rpm_limit = max(1, int(settings.GEMINI_MAX_RPM))
            req_today = int(self._state.get("gemini_requests_today", 0))
            rpm_used = len(self._state.get("rpm_timestamps", []))
            within_quota = key_configured and (
                not settings.GEMINI_FREE_TIER_ONLY
                or (cooldown_rem == 0 and req_today < daily_limit and rpm_used < rpm_limit)
            )
            return {
                "free_tier_only": bool(settings.GEMINI_FREE_TIER_ONLY),
                "key_configured": key_configured,
                "within_quota": within_quota,
                "model": settings.GEMINI_MODEL,
                "utc_date": self._state.get("utc_date"),
                "requests_today": req_today,
                "daily_limit": daily_limit,
                "remaining_today": max(0, daily_limit - req_today),
                "rpm_used": rpm_used,
                "rpm_limit": rpm_limit,
                "in_cooldown": cooldown_rem > 0,
                "cooldown_remaining_seconds": cooldown_rem,
                "quota_exhausted_events": int(self._state.get("quota_exhausted_events", 0)),
                "last_gemini_error": self._state.get("last_gemini_error"),
                "last_fallback_reason": self._state.get("last_fallback_reason"),
                "last_provider_used": self._state.get("last_provider_used"),
                "provider_counts": dict(self._state.get("provider_counts", {})),
            }


_tracker_lock = threading.Lock()
_tracker_instance: Optional[AIQuotaTracker] = None


def get_quota_tracker() -> AIQuotaTracker:
    global _tracker_instance
    with _tracker_lock:
        if _tracker_instance is None:
            _tracker_instance = AIQuotaTracker()
        return _tracker_instance


def reset_quota_tracker_for_tests(state_path: Optional[Path] = None) -> AIQuotaTracker:
    global _tracker_instance
    with _tracker_lock:
        _tracker_instance = AIQuotaTracker(state_path=state_path)
        return _tracker_instance
