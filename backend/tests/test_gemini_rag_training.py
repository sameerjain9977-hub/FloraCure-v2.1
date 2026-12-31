"""FloraCure v2.1 — Gemini Free-Tier, Quota, Grounding, Knowledge Enrichment & Background Training Tests."""

from __future__ import annotations

import json
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from backend.app.agent.assistant import BotanicalAssistant
from backend.app.agent.providers.base import ProviderResponse, ToolCall
from backend.app.agent.providers.gemini import GeminiProvider, GeminiQuotaExceededError
from backend.app.agent.providers.quota import (
    get_quota_tracker,
    reset_quota_tracker_for_tests,
    sanitize_error_message,
)
from backend.app.agent.providers.router import AIProviderRouter
from backend.app.agent.rag import clear_rag_cache, retrieve
from backend.app.agent.rag.enrichment import (
    generate_enrichment_candidate,
    review_enrichment_candidate,
    verify_enrichment_grounding,
)
from backend.app.core.security import create_access_token, get_password_hash
from backend.app.database.session import SessionLocal
from backend.app.main import app
from backend.app.ml.background_trainer import (
    BackgroundTrainingManager,
    reset_training_manager_for_tests,
)
from backend.app.models.user import User

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_quota_state(tmp_path):
    state_file = tmp_path / "ai_quota_state.json"
    reset_quota_tracker_for_tests(state_file)
    yield
    reset_quota_tracker_for_tests(None)


@pytest.fixture(scope="module")
def role_tokens():
    db = SessionLocal()
    try:
        admin_email = "gemini.audit.admin@floracure.org"
        user_email = "gemini.audit.user@floracure.org"
        admin = db.query(User).filter(User.email == admin_email).first()
        if not admin:
            admin = User(
                email=admin_email,
                hashed_password=get_password_hash("AdminAuditPass123!"),
                full_name="Gemini Audit Admin",
                role="admin",
                is_active=True,
                is_verified=True,
            )
            db.add(admin)

        user = db.query(User).filter(User.email == user_email).first()
        if not user:
            user = User(
                email=user_email,
                hashed_password=get_password_hash("UserAuditPass123!"),
                full_name="Gemini Audit User",
                role="user",
                is_active=True,
                is_verified=True,
            )
            db.add(user)
        db.commit()
        db.refresh(admin)
        db.refresh(user)
        return {
            "admin_headers": {"Authorization": f"Bearer {create_access_token(str(admin.id), role='admin')}"},
            "user_headers": {"Authorization": f"Bearer {create_access_token(str(user.id), role='user')}"},
            "user_id": str(user.id),
        }
    finally:
        db.close()


def test_gemini_quota_enforcement_and_key_sanitization(monkeypatch):
    from backend.app.core import config as cfg_mod

    monkeypatch.setattr(cfg_mod.settings, "GEMINI_MAX_RPM", 2)
    monkeypatch.setattr(cfg_mod.settings, "GEMINI_MAX_RPD", 3)
    monkeypatch.setattr(cfg_mod.settings, "GEMINI_FREE_TIER_ONLY", True)

    fake_key = "dummy-gemini-unit-test-key-0001"
    provider = GeminiProvider(api_key=fake_key)

    ok_resp = MagicMock()
    ok_resp.status_code = 200
    ok_resp.json.return_value = {
        "candidates": [{"content": {"parts": [{"text": "Verified FloraCure response."}]}}]
    }

    with patch("httpx.Client.post", return_value=ok_resp):
        assert provider.generate([{"role": "user", "content": "Hello"}]).provider_name == "gemini"
        assert provider.generate([{"role": "user", "content": "Hello"}]).provider_name == "gemini"
        # Third call in the same minute exceeds GEMINI_MAX_RPM=2 without making any HTTP request
        with pytest.raises(GeminiQuotaExceededError):
            provider.generate([{"role": "user", "content": "Third call blocked"}])

    snap = get_quota_tracker().get_snapshot(api_key=fake_key)
    assert snap["requests_today"] == 2
    assert snap["rpm_used"] == 2
    assert snap["within_quota"] is False
    assert fake_key not in json.dumps(snap)
    assert fake_key not in sanitize_error_message(f"Error calling key={fake_key} on API")
    monkeypatch.setattr(cfg_mod.settings, "GEMINI_API_KEY", fake_key)
    assert fake_key not in sanitize_error_message(f"Error calling {fake_key} on API")


def test_gemini_429_triggers_cooldown_and_auto_fallback_to_ollama_then_rag():
    db = SessionLocal()
    try:
        provider = GeminiProvider(api_key="dummy-gemini-unit-test-429-key")
        resp_429 = MagicMock()
        resp_429.status_code = 429
        resp_429.text = "RESOURCE_EXHAUSTED: free tier quota limit"

        with patch("httpx.Client.post", return_value=resp_429):
            with pytest.raises(GeminiQuotaExceededError):
                provider.generate([{"role": "user", "content": "Tell me about Tulsi"}])

        # Router must now skip Gemini (cooldown active) and fall back to Ollama -> Fallback
        router = AIProviderRouter(db=db)
        with patch.object(router.gemini, "api_key", "dummy-gemini-unit-test-429-key"):
            with patch.object(router.ollama, "is_available", return_value=True):
                with patch.object(
                    router.ollama,
                    "generate",
                    return_value=ProviderResponse(content="Tulsi (*Ocimum tenuiflorum*) via Ollama.", provider_name="ollama"),
                ):
                    res = router.generate([{"role": "user", "content": "Tell me about Tulsi"}], preferred_provider="auto")
                    assert res.provider_name == "ollama"

            # When Ollama is also offline, router cleanly uses offline verified fallback
            with patch.object(router.ollama, "is_available", return_value=False):
                res_fb = router.generate([{"role": "user", "content": "Tell me about Tulsi"}], preferred_provider="auto")
                assert res_fb.provider_name == "fallback"
                assert "Ocimum tenuiflorum" in res_fb.content
    finally:
        db.close()


def test_ollama_tool_call_synthesis_loop_fix(role_tokens):
    db = SessionLocal()
    try:
        assistant = BotanicalAssistant(db=db, user_id=role_tokens["user_id"])
        call_tools_seen = []

        def fake_generate(messages, tools=None, system_prompt=None, preferred_provider=None):
            call_tools_seen.append(tools is not None)
            if len(call_tools_seen) == 1:
                return ProviderResponse(
                    content="",
                    tool_calls=[ToolCall(tool_name="get_herb_details", arguments={"common_name": "Tulsi"})],
                    provider_name="ollama",
                    finish_reason="tool_calls",
                )
            # Second pass must have tools=None so local Qwen doesn't loop forever
            assert tools is None
            return ProviderResponse(
                content="Tulsi (*Ocimum tenuiflorum*) belongs to the Lamiaceae family and is documented in FloraCure.",
                provider_name="ollama",
                finish_reason="stop",
            )

        with patch.object(assistant.router, "generate", side_effect=fake_generate):
            text, tools_rec, provider = assistant.process_message(
                "Tell me about Tulsi botanical profile",
                conversation_history=[],
                preferred_provider="ollama",
            )

        assert call_tools_seen == [True, False]
        assert provider == "ollama"
        assert len(tools_rec) == 1 and tools_rec[0]["tool"] == "get_herb_details"
        assert "Ocimum tenuiflorum" in text
        assert len(assistant.last_citations) >= 1
    finally:
        db.close()


def test_strict_floracure_grounding_blocks_ungrounded_llm_hallucination(role_tokens):
    db = SessionLocal()
    try:
        assistant = BotanicalAssistant(db=db, user_id=role_tokens["user_id"])
        # Even if Gemini were tricked/returns external claim on an unknown plant, grounding blocks it
        fake_llm_resp = ProviderResponse(
            content="Xanthia mystica grows on tropical volcanic islands according to external lore.",
            provider_name="gemini",
        )
        with patch.object(assistant.router, "generate", return_value=fake_llm_resp):
            text, _, provider = assistant.process_message(
                "Tell me about Xanthia mystica",
                conversation_history=[],
                preferred_provider="gemini",
            )
        assert provider == "fallback"
        assert "could not find a verified record" in text.lower()
    finally:
        db.close()


def test_enrichment_generation_and_admin_approval_workflow(role_tokens, tmp_path):
    db = SessionLocal()
    cands_file = tmp_path / "candidates.json"
    approved_file = tmp_path / "approved.json"
    try:
        ok, ratio = verify_enrichment_grounding(
            "Powdery mildew on mint thrives in stagnant humidity and can be managed by airflow.",
            "Powdery mildew on mint thrives in humid stagnant air; improve ventilation and sunlight.",
        )
        assert ok is True and ratio >= 0.45

        bad_ok, _ = verify_enrichment_grounding(
            "Apply Roundup glyphosate herbicide and Fusarium fungus spray immediately.",
            "Water Tulsi at the soil base and keep foliage dry.",
        )
        assert bad_ok is False

        cand = generate_enrichment_candidate(
            db=db,
            created_by="admin@floracure.org",
            source_type="approved_document",
            source_ref="DOC-KALMEGH-CARE",
            title="Kalmegh Shade Tolerance Study",
            raw_text=(
                "Kalmegh (Andrographis paniculata) grows reliably in partial afternoon shade with well-drained loamy soil "
                "and requires minimal supplementary nitrogen during early vegetative growth."
            ),
            match_terms=["kalmegh", "andrographis"],
            preferred_provider="deterministic",
            candidates_path=cands_file,
        )
        assert cand["status"] == "pending"
        assert cand["evidence_verified"] is True

        reviewed = review_enrichment_candidate(
            candidate_id=cand["id"],
            decision="approved",
            reviewer_email="admin@floracure.org",
            review_notes="Verified internal botanical curation.",
            candidates_path=cands_file,
            approved_path=approved_file,
        )
        assert reviewed["status"] == "approved"
        saved_approved = json.loads(approved_file.read_text(encoding="utf-8"))
        assert len(saved_approved["sources"]) == 1
        assert "Kalmegh" in saved_approved["sources"][0]["title"]
    finally:
        clear_rag_cache()
        db.close()


def test_admin_only_endpoints_rbac_and_status_telemetry(role_tokens):
    # Ordinary user cannot access knowledge enrichment or background training APIs
    for method, url, payload in (
        ("GET", "/api/v1/admin/knowledge/candidates", None),
        ("POST", "/api/v1/admin/knowledge/enrich", {"source_type": "herb", "source_ref": "Tulsi"}),
        ("GET", "/api/v1/admin/training/status", None),
        ("POST", "/api/v1/admin/training/start", {"target": "disease", "epochs": 1}),
        ("POST", "/api/v1/admin/training/rollback/disease", None),
    ):
        resp = client.request(method, url, headers=role_tokens["user_headers"], json=payload)
        assert resp.status_code == 403

    # Admin telemetry status succeeds cleanly and exposes no secrets
    stat_resp = client.get("/api/v1/admin/system-status", headers=role_tokens["admin_headers"])
    assert stat_resp.status_code == 200
    body = stat_resp.json()
    assert "gemini_quota" in body["assistant_service"]
    assert "rag_stats" in body["assistant_service"]
    assert "disease_checkpoint_present" in body["identification_service"]

    chat_status = client.get("/api/v1/chat/status")
    assert chat_status.status_code == 200
    assert "gemini_quota" in chat_status.json()
    assert "rag_stats" in chat_status.json()


def test_background_training_validation_promotion_and_rollback(tmp_path):
    herb_ckpt = tmp_path / "best_model.pt"
    dis_ckpt = tmp_path / "disease_best_model.pt"
    herb_ckpt.write_bytes(b"ORIGINAL_HERB_WEIGHTS")
    dis_ckpt.write_bytes(b"ORIGINAL_DISEASE_WEIGHTS_V1")

    manager = BackgroundTrainingManager(
        registry_path=tmp_path / "training_registry.json",
        staging_dir=tmp_path / "staging",
        backups_dir=tmp_path / "backups",
        herb_checkpoint=herb_ckpt,
        disease_checkpoint=dis_ckpt,
    )

    def fake_trainer(job, candidate_path: Path):
        time.sleep(0.05)
        candidate_path.write_bytes(b"IMPROVED_DISEASE_WEIGHTS_V2")
        return {"accuracy": 0.97, "macro_f1": 0.97, "num_test_samples": 142}

    job = manager.start_training(
        target="disease",
        epochs=2,
        initiated_by="admin@floracure.org",
        custom_runner=fake_trainer,
    )
    # Active live checkpoint stays completely untouched while job runs/stages
    assert dis_ckpt.read_bytes() == b"ORIGINAL_DISEASE_WEIGHTS_V1"

    for _ in range(30):
        st = manager.get_status()
        if not st["is_training"]:
            break
        time.sleep(0.03)

    st = manager.get_status()
    assert st["jobs"][0]["status"] == "validated"
    assert st["jobs"][0]["validation_passed"] is True
    assert dis_ckpt.read_bytes() == b"ORIGINAL_DISEASE_WEIGHTS_V1"

    promoted = manager.promote_candidate(job["job_id"])
    assert promoted["status"] == "promoted"
    assert dis_ckpt.read_bytes() == b"IMPROVED_DISEASE_WEIGHTS_V2"
    assert len(manager.get_status()["models"]["disease"]["backups"]) == 1

    rolled = manager.rollback_checkpoint("disease")
    assert rolled["target"] == "disease"
    assert dis_ckpt.read_bytes() == b"ORIGINAL_DISEASE_WEIGHTS_V1"
