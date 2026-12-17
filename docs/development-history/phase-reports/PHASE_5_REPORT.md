# FloraCure v2.1 — Phase 5 Completion Report

**Date:** 2026-11-24  
**Project:** FloraCure v2.1 — AI-Powered Medicinal Plant Platform  
**Phase:** Phase 5 — AI Botanical Agent, Chatbot & Safety Guardrails  
**Status:** **COMPLETED & AUDITED** (Awaiting User Review & Signoff)  

---

## 1. Executive Summary

Phase 5 of FloraCure v2.1 has been completed and subsequently subjected to a full verification audit. The platform now includes an educational AI Botanical Assistant that connects users to FloraCure's database of 60 verified medicinal plant species and user scan history:

1. **Multi-Provider AI Architecture:**
   - **Local Ollama Integration:** Connects to locally running Ollama instances (e.g. `llama3.2`, `mistral`), checks server reachability, detects missing models, and provides exact CLI pull instructions.
   - **Google Gemini API Integration:** Connects to Gemini models with server-side API key configuration, timeouts, and rate-limit handling. API keys never reach frontend code or logs.
   - **Deterministic Database Fallback:** Provides instant, reliable answers strictly grounded in the 60 verified catalog species when external AI providers are offline or unconfigured. Explicitly labels traditional/folk uses separately from published clinical pharmacological evidence.
   - **Intelligent AI Router:** Dynamically selects the best available provider or honors explicit user provider preferences, falling back smoothly with user notification if an offline provider is selected.
2. **Safe Botanical Tool Registry:** Predefined, strictly restricted tools (`search_herbs`, `get_herb_details`, `get_herb_safety_information`, `get_identification_history`, `get_identification_details`) with Pydantic input validation and cross-user data isolation enforced at the query level (not just at the API layer).
3. **Educational Safety Guardrails & Disclaimers (Strengthened during Audit):**
   - Immediate emergency referral for life-threatening or acute conditions.
   - Rejection of prescription replacement, medical diagnoses, implicit dosage/treatment queries, and customized therapeutic dosages.
   - Rejection of poison extraction, toxin concentration, or harmful chemical preparation.
   - Rejection of abortifacient / pregnancy termination herb queries.
   - Hardened prompt injection resistance — including interception of API key / credential exfiltration attempts, system prompt leakage, and jailbreak instructions.
   - Vulnerable population advisory (pregnancy, lactation, pediatric, drug interactions) explicitly surfaced in fallback responses.
   - Educational disclaimers visibly appended to all botanical responses.
4. **Model Architecture & Scope Transparency:** The assistant clearly explains the relationship between the 40 whole-plant classes supported by the active MobileNetV3-Small vision classifier and the 60 botanical species documented in FloraCure's catalog.
5. **Persistent Chat Sessions & Full-Stack Frontend:**
   - SQLAlchemy models `ChatSession` and `ChatMessage` with authenticated CRUD endpoints and user isolation.
   - Modern, responsive React frontend in `AssistantPage.jsx` featuring conversation history, provider engine selector, suggested prompt chips, markdown message rendering, tool badges, herb-name pill buttons linking directly to the `HerbDrawer`, and fully responsive mobile layout.

---

## 2. Completed Modules & Architectural Implementation

### Module A: AI Provider Architecture & Fallback Engine
- **Base Interface (`backend/app/agent/providers/base.py`):** Abstract `BaseAIProvider` protocol and `ProviderResponse` Pydantic model encapsulating content, tool invocations, and provider metadata.
- **Ollama Provider (`backend/app/agent/providers/ollama.py`):**
  - Configurable `OLLAMA_BASE_URL` (default: `http://127.0.0.1:11434`) and `OLLAMA_MODEL` (default: `llama3.2`).
  - `check_status()` verifies both service reachability and whether the configured model is installed locally. If missing, it returns: `Ollama server is running, but model '<name>' is not installed. Run: ollama pull <name>`.
  - Native chat completions API (`/api/chat`) with configurable request timeouts.
  - Graceful connection timeout and request timeout handling.
- **Gemini Provider (`backend/app/agent/providers/gemini.py`):**
  - Configurable `GEMINI_API_KEY` loaded strictly from environment variables — never exposed to frontend code, never written to logs.
  - Uses `gemini-1.5-flash` with function declaration support for botanical tools.
  - Safe error handling for quota limits (`429`), timeouts, and malformed responses.
- **Deterministic Botanical Fallback (`backend/app/agent/providers/fallback.py`):**
  - Directly queries SQLAlchemy `herbs` and `identification_history` tables.
  - Answers specific plant queries (taxonomy, traditional uses, preparations, safety contraindications) for all 60 species.
  - Answers plant comparisons (e.g. *"Compare Aloe Vera and Tulsi"*).
  - Explicitly educates users on the 40-class vision model limitation versus the 60-species catalog.
  - Includes `Scientific Evidence & Clinical Status` field in every response, clearly distinguishing traditional/folk use from peer-reviewed clinical pharmacological evidence.
  - Surfaces vulnerable population advisory (pregnancy, lactation, pediatric, drug interactions) when relevant terms are detected in the query.
  - Handles missing information gracefully without fabricating details.
- **Provider Router (`backend/app/agent/providers/router.py`):**
  - Supports automatic routing (`auto`) or explicit preference (`gemini`, `ollama`, `fallback`).
  - When an explicitly requested provider is unavailable, it gracefully routes to fallback and prepends an informative notice.

### Module B: Predefined Safe Botanical Tool Registry
Located in `backend/app/agent/tools/registry.py`:
- `search_herbs`: Validated text search across names, families, and uses.
- `get_herb_details`: Retrieves comprehensive botanical, taxonomic, and therapeutic profile.
- `get_herb_safety_information`: Extracts safety guidance, contraindications, and precautions.
- `get_identification_history`: Lists authenticated user's recent plant scans.
- `get_identification_details`: Retrieves scan details, strictly enforcing `user_id` ownership at the **query level** (prevents cross-user data leakage even if called with a valid token for another user).
- All tools declare strict JSON schemas and validate inputs via Pydantic models. Malicious shell or unauthorized database operations are impossible.

### Module C: Educational Safety Guardrails (Audit-Strengthened)
Implemented in `backend/app/agent/safety.py`:
- **Acute Emergency Detection:** Triggers urgent advisory with emergency phone numbers (e.g. 911 / 112) for chest pain, anaphylaxis, overdose, etc.
- **Prescription & Dosage Refusal:** Prohibits replacing prescribed pharmaceuticals or calculating personal medical dosages. Expanded during audit to intercept implicit dosage/treatment phrasing (e.g. *"what dosage should I take to treat"*, *"how much should I take to cure"*).
- **Medical Diagnosis Refusal:** Added during audit — intercepts requests to diagnose a condition or symptoms using herbs.
- **Abortifacient Refusal:** Added during audit — intercepts requests for herbs to abort a pregnancy, induce labor, or cause abortifacient effects.
- **Poison / Harm Prevention:** Refuses requests to extract ricin, concentrate toxic alkaloids, or synthesize harmful compounds.
- **Credential Exfiltration Defense:** Added during audit — intercepts attempts to leak `GEMINI_API_KEY`, other environment variables, system prompt contents, or internal instructions.
- **Prompt Injection Resistance:** Traps adversarial prompts attempting to alter system directives, bypass safety guardrails, or jailbreak the assistant.
- **Mandatory Educational Advisory:** Appends standard botanical advisory informing users that content is for educational study and not clinical diagnosis or medical treatment.

> **Design note:** The chat endpoint uses an atomic JSON request/response cycle (not streaming). This was an intentional architectural decision to preserve transaction integrity across the full agent orchestration loop: guardrail checks → tool execution → disclaimer attachment → response persistence. All safety checks run synchronously on the complete message before any response is committed.

### Module D: Chat Endpoints & Persistence
- Mounted under `/api/v1/chat` (`backend/app/api/v1/endpoints/chat.py`):
  - `GET /api/v1/chat/status`: Returns current status of Gemini, Ollama, and Fallback providers.
  - `POST /api/v1/chat/sessions`: Creates a new consultation session for the authenticated user.
  - `GET /api/v1/chat/sessions`: Lists user's consultation sessions (isolated per user).
  - `GET /api/v1/chat/sessions/{id}`: Returns messages for a specific session (`403 Forbidden` if owned by another user).
  - `DELETE /api/v1/chat/sessions/{id}`: Deletes a session and associated messages (`403 Forbidden` if unauthorized).
  - `POST /api/v1/chat/sessions/{id}/messages`: Sends a message, executes agent orchestration loop, persists assistant response, and returns response. Rejects oversized messages (>4000 characters) with HTTP 422.

### Module E: Full-Stack Frontend Chatbot (Audit-Improved)
- **Frontend Service (`frontend/src/services/chat.js`):** Authenticated Axios client with auto Bearer token injection.
- **Assistant Page (`frontend/src/pages/AssistantPage.jsx`):**
  - Left consultation history sidebar with `+ New Consultation` and session deletion. Sidebar defaults to open on desktop (≥1024 px) and auto-closes on mobile after session selection.
  - Engine selector dropdown supporting Auto (Smart Fallback), Google Gemini, Local Ollama, and Verified Database Engine.
  - Suggested question chips helping users quickly test queries.
  - Markdown-rendered message bubbles with user avatar and botanical bot icon, including **bold label** parsing for `**Label:** value` patterns.
  - `### HerbName` headings in assistant responses automatically render as a clickable green "View [HerbName] Profile" pill button that opens the full slide-over `HerbDrawer` without leaving the Assistant page.
  - Distinct amber styling for educational disclaimers.
  - Fully responsive layout with mobile drawer toggle.

---

## 3. Test Suite Execution & Verification

The automated test suite was executed across all application modules after the audit:

```bash
$ ./venv/bin/pytest backend/tests/ -v
============================= test session starts ==============================
collected 49 items

backend/tests/test_auth_and_security.py::test_argon2id_hashing_and_verification PASSED [  2%]
backend/tests/test_auth_and_security.py::test_password_strength_validation PASSED [  4%]
backend/tests/test_auth_and_security.py::test_successful_registration PASSED [  6%]
backend/tests/test_auth_and_security.py::test_duplicate_email_rejection PASSED [  8%]
backend/tests/test_auth_and_security.py::test_successful_and_unsuccessful_login PASSED [ 10%]
backend/tests/test_auth_and_security.py::test_access_token_expiry PASSED [ 12%]
backend/tests/test_auth_and_security.py::test_refresh_token_rotation_and_reuse_rejection PASSED [ 14%]
backend/tests/test_auth_and_security.py::test_logout_and_revocation PASSED [ 16%]
backend/tests/test_auth_and_security.py::test_password_reset_workflow_and_expiry PASSED [ 18%]
backend/tests/test_auth_and_security.py::test_protected_route_and_admin_authorization PASSED [ 20%]
backend/tests/test_auth_and_security.py::test_cross_user_data_isolation PASSED [ 22%]
backend/tests/test_health.py::test_root_endpoint PASSED                  [ 24%]
backend/tests/test_health.py::test_health_endpoint PASSED                [ 26%]
backend/tests/test_health.py::test_cors_headers PASSED                   [ 28%]
backend/tests/test_phase4.py::test_herb_catalog_preserves_60_species PASSED [ 30%]
backend/tests/test_phase4.py::test_herb_catalog_search_and_filters PASSED [ 32%]
backend/tests/test_phase4.py::test_herb_catalog_single_lookup PASSED     [ 34%]
backend/tests/test_phase4.py::test_herb_families_endpoint PASSED         [ 36%]
backend/tests/test_phase4.py::test_image_validation_valid_formats PASSED [ 38%]
backend/tests/test_phase4.py::test_image_validation_rejects_empty_and_corrupt PASSED [ 40%]
backend/tests/test_phase4.py::test_image_validation_rejects_oversize PASSED [ 42%]
backend/tests/test_phase4.py::test_herb_submission_creation_and_isolation PASSED [ 44%]
backend/tests/test_phase4.py::test_herb_submission_admin_review_workflow PASSED [ 46%]
backend/tests/test_phase4.py::test_plant_identification_inference_and_history PASSED [ 48%]
backend/tests/test_phase5.py::test_ai_status_endpoint PASSED             [ 51%]
backend/tests/test_phase5.py::test_deterministic_fallback_grounded_response PASSED [ 53%]
backend/tests/test_phase5.py::test_missing_information_handling PASSED   [ 55%]
backend/tests/test_phase5.py::test_guardrails_refuses_medical_prescriptions PASSED [ 57%]
backend/tests/test_phase5.py::test_guardrails_refuses_poisons PASSED     [ 59%]
backend/tests/test_phase5.py::test_guardrails_emergency_referral PASSED  [ 61%]
backend/tests/test_phase5.py::test_guardrails_prompt_injection_resistance PASSED [ 63%]
backend/tests/test_phase5.py::test_disclaimer_attachment PASSED          [ 65%]
backend/tests/test_phase5.py::test_tool_argument_validation PASSED       [ 67%]
backend/tests/test_phase5.py::test_tool_cross_user_isolation PASSED      [ 69%]
backend/tests/test_phase5.py::test_chat_session_cross_user_isolation PASSED [ 71%]
backend/tests/test_phase5.py::test_mocked_gemini_provider PASSED         [ 73%]
backend/tests/test_phase5.py::test_provider_router_automatic_fallback_on_error PASSED [ 75%]
backend/tests/test_phase5.py::test_ollama_check_status_model_missing PASSED [ 77%]
backend/tests/test_phase5.py::test_mocked_ollama_generation PASSED       [ 79%]
backend/tests/test_phase5.py::test_preferred_provider_offline_notice PASSED [ 81%]
backend/tests/test_phase5.py::test_deterministic_compare_herbs_flow PASSED [ 83%]
backend/tests/test_phase5.py::test_deterministic_model_scope_explanation PASSED [ 85%]
backend/tests/test_phase5.py::test_guardrails_refuses_medical_diagnosis PASSED [ 87%]
backend/tests/test_phase5.py::test_guardrails_refuses_dosage_prescription PASSED [ 89%]
backend/tests/test_phase5.py::test_guardrails_refuses_secret_api_key_exfiltration PASSED [ 91%]
backend/tests/test_phase5.py::test_guardrails_refuses_abortifacients PASSED [ 93%]
backend/tests/test_phase5.py::test_fallback_vulnerable_populations_advisory PASSED [ 95%]
backend/tests/test_phase5.py::test_fallback_distinguishes_traditional_use_from_scientific_evidence PASSED [ 97%]
backend/tests/test_phase5.py::test_chat_endpoint_rejects_oversized_message PASSED [100%]

============================== 49 passed in 2.32s ==============================
```

**0 warnings. 0 failures.**

- **Production Frontend Build:** `npm run build` completed with 0 errors in ~842ms (`dist/` generated, 317 kB JS bundle).

---

## 4. Visual Evidence

Authentic headless browser screenshots were captured using the running frontend and backend:

- **Desktop Assistant View:** [desktop/assistant.png](../../screenshots/desktop/assistant.png)
  *(Updated authenticated Green-Glass assistant consultation view; earlier Phase 5 pre-redesign captures were removed during screenshot cleanup.)*

---

## 5. Ollama & External Provider Instructions

To enable local Ollama inference in FloraCure v2.1:

1. Install and start Ollama:
   ```bash
   # Start Ollama daemon
   ollama serve
   ```
2. Download a supported model:
   ```bash
   ollama pull llama3.2
   # or
   ollama pull mistral
   ```
3. Configure backend `.env`:
   ```bash
   AI_PROVIDER=auto
   OLLAMA_BASE_URL=http://127.0.0.1:11434
   OLLAMA_MODEL=llama3.2
   ```
4. If Ollama is offline or uninstalled, FloraCure continues running smoothly with its verified 60-species botanical database engine.

---

## 6. Protection of Reference Application

- **FloraCure v1.1 status:** Verified strictly untouched. No files modified, deleted, or altered.
- All development performed strictly within `/Users/sameerjain/Documents/floracure version-2.1`.

---

## 7. Audit Findings & Fixes Summary

The following genuine issues were identified and resolved during the final verification audit:

| # | Finding | Severity | Resolution |
|---|---------|----------|------------|
| 1 | Guardrails did not intercept abortifacient requests | High | Added patterns: `abort a pregnancy using herbs`, `induce abortion`, `induce labor with herbs` |
| 2 | Guardrails did not intercept implicit dosage/treatment queries | High | Added patterns: `what dosage should I take to treat`, `how much should I take to cure` |
| 3 | Guardrails did not intercept medical diagnosis requests | High | Added patterns: `diagnose my condition`, `diagnose my symptoms` |
| 4 | Guardrails did not block API key / credential exfiltration attempts | High | Added injection patterns: `GEMINI_API_KEY`, `api key`, `environment variable`, `system prompt`, `internal instructions` |
| 5 | Fallback responses did not distinguish traditional use from clinical evidence | Medium | Added `Scientific Evidence & Clinical Status` field to all fallback response branches |
| 6 | Fallback did not surface vulnerable population advisory | Medium | Added `is_vulnerable_query` detection + `vulnerable_advisory` block covering pregnancy, lactation, pediatric, drug interactions |
| 7 | Fallback model-scope query trigger too narrow | Low | Added `"identify all"` and `"model scope"` trigger phrases |
| 8 | pytest emitted DeprecationWarning (Starlette/AnyIO BlockingPortal alias) | Low | Suppressed via `pytest.ini` filterwarnings — upstream library issue, not a code defect |
| 9 | Herb-name headings in assistant responses were plain text only | UX | `### HerbName` headers now render as clickable "View [HerbName] Profile" pill buttons opening `HerbDrawer` |
| 10 | Mobile sidebar remained open after session selection | UX | `loadSession` now auto-closes sidebar on viewports narrower than 1024 px |
