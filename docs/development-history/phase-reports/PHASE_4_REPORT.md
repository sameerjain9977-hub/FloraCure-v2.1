# FloraCure v2.1 — Phase 4 Completion Report

**Date:** 2026-11-24  
**Project:** FloraCure v2.1 — AI-Powered Medicinal Plant Platform  
**Phase:** Phase 4 — Herb Catalog, Submissions & Plant Identification Flow  
**Status:** **COMPLETED** (Awaiting User Review & Signoff)  

---

## 1. Executive Summary

Phase 4 of FloraCure v2.1 has been completed in accordance with non-negotiable architectural rules. The application now features an end-to-end botanical intelligence workflow:
- **Canonical Herb Catalog:** Seeding and serving all 60 verified medicinal plant species (40 DIMPSAR classes + 20 regional Indian medicinal species).
- **MobileNetV3-Small Inference:** Production neural network execution using the cryptographically verified checkpoint (`best_model.pt`, SHA-256: `ed5e9fac35ae1c974ab5a00e5852f161afe4f29126f93ec333b5ba819df351c4`) with aspect-preserving letterbox transforms and top-3 ranked confidence scores.
- **Secure Image Upload Service:** Byte-level validation (Pillow decodes), 5 MB file size limit, decompression bomb prevention, UUID random filenames, and automatic thumbnail generation.
- **Herb Submissions & Admin Review:** Community specimen submission, user-isolated `/my` queries, and admin review workflow with feedback and timestamps.
- **Full-Stack Frontend Integration:** Modern responsive UI featuring an interactive Herb Library with search and family filters, slide-over Herb Detail Drawer, Specimen Submission Modal, Plant Identification Studio with live progress meter, and Scan History with cross-user ownership isolation.

---

## 2. Key Modules Completed

### Module A: Herb Catalog & Idempotent Seeding
- **Data Architecture:** Created `backend/app/data/canonical_herbs_data.json` and `canonical_herbs_data.py` containing complete botanical profiles (accepted scientific names, botanical families, descriptions, traditional uses, preparation methods, safety precautions, contraindications, GBIF taxon keys, iNaturalist taxon IDs, synonyms, and attributions).
- **Idempotent Seed Script:** `backend/scripts/seed_herbs.py` safely populates the database using `common_name` uniqueness. Verified across multiple executions (0 duplicates created).
- **Catalog REST Endpoints:**
  - `GET /api/v1/herbs`: Paginated listing with text search, family filter, AI-supported filter, and verification status filter.
  - `GET /api/v1/herbs/{id}`: Single herb lookup with detailed relationships.
  - `GET /api/v1/herbs/families`: Distinct botanical families list with item counts.
  - `GET /api/v1/herbs/search`: Dedicated fast search endpoint.

### Module B: Herb Submissions & Admin Review
- **User Submissions:** Authenticated users can submit unknown specimens with photo upload via `POST /api/v1/submissions`.
- **Ownership Isolation:** Users can view their own submissions via `GET /api/v1/submissions/my` and `GET /api/v1/submissions/{id}`. Attempts by another user to view someone else's submission return `403 Forbidden`.
- **Admin Review Workflow:** Admins can view all submissions (`GET /api/v1/submissions/admin`) and approve or reject submissions with feedback (`PATCH /api/v1/submissions/admin/{id}/review`). Reviewer ID and timestamp are permanently recorded.

### Module C: Secure Image Upload Service
- **Implementation:** `backend/app/services/image_service.py`.
- **Format Verification:** Restricts uploads strictly to `JPEG`, `PNG`, and `WEBP`.
- **Content Inspection:** Employs `PIL.Image.open()` and `img.load()` to catch corrupted, malformed, or fake image files.
- **Decompression Bomb Protection:** Traps `Image.DecompressionBombWarning` and `Image.DecompressionBombError`.
- **File System Hardening:** Generates unique UUID filenames, preventing directory traversal and overwrites. Stores files in `uploads/scans/`, `uploads/thumbnails/`, and `uploads/submissions/`.
- **Thumbnails:** Automatically creates aspect-preserving 300x300 thumbnails using Lanczos resampling.
- **Static File Serving:** Mounted under `/uploads` in FastAPI.

### Module D: MobileNetV3-Small Inference & Identification Flow
- **Model Checkpoint:** Preserved from v1.1 and verified with SHA-256 hash `ed5e9fac35ae1c974ab5a00e5852f161afe4f29126f93ec333b5ba819df351c4`.
- **Inference Service:** `backend/app/ml/inference.py` loads the model as a thread-safe singleton, verifies class indices 0..39, applies letterbox padding to 224x224 (RGB `124, 116, 104`), normalizes using ImageNet mean and std, and calculates top-k softmax probabilities.
- **Identification Endpoints:**
  - `POST /api/v1/identification`: Uploads plant image, runs inference, enriches with database herb metadata, and logs to `identification_history`.
  - `GET /api/v1/identification/history`: Returns authenticated user's scan history.
  - `GET /api/v1/identification/history/{id}`: Single scan lookup with strict ownership check (`403 Forbidden` if unauthorized).
  - `DELETE /api/v1/identification/history/{id}`: Deletes user's scan record.

### Module E: Frontend Implementation
- **Services:** `herbs.js`, `submissions.js`, `identification.js`, with automatic Bearer token injection.
- **Herb Library Page (`/herbs`):**
  - Instant search across common names, scientific names, and synonyms.
  - Dynamic botanical family dropdown filter.
  - Category tabs: All Species (60), AI Vision Supported (40), Botanical Reference (20).
  - Botanical cards displaying common name, scientific name, family, AI model badge, and dataset source.
  - "Submit Specimen" action button opening modal.
- **Herb Detail Drawer:** Slide-over drawer with botanical description, traditional uses, preparation methods, safety precautions, contraindications, GBIF link, iNaturalist link, and source attribution.
- **Herb Submission Modal:** Validated specimen submission dialog with live photo preview.
- **Plant Identification Studio (`/identify`):**
  - Drag-and-drop file upload with preview.
  - Real-time scanning animation during inference.
  - Primary candidate card with confidence score and animated progress bar.
  - Top 3 alternative ranked candidates.
  - One-click button to open identified plant's full botanical profile in the drawer.
  - Safety and educational health advisory alert.
- **History Page (`/history`):** Real user scan history showing thumbnail, prediction, date, confidence, link to botanical profile, and delete action.

---

## 3. Test Suite & Verification Results

All automated test suites were executed against the running backend:

```bash
$ ./venv/bin/pytest backend/tests/ -v
======================== 24 passed, 1 warning in 2.01s =========================
```

### Tests Executed:
1. `test_argon2id_hashing_and_verification` — PASSED
2. `test_password_strength_validation` — PASSED
3. `test_successful_registration` — PASSED
4. `test_duplicate_email_rejection` — PASSED
5. `test_successful_and_unsuccessful_login` — PASSED
6. `test_access_token_expiry` — PASSED
7. `test_refresh_token_rotation_and_reuse_rejection` — PASSED
8. `test_logout_and_revocation` — PASSED
9. `test_password_reset_workflow_and_expiry` — PASSED
10. `test_protected_route_and_admin_authorization` — PASSED
11. `test_cross_user_data_isolation` — PASSED
12. `test_root_endpoint` — PASSED
13. `test_health_endpoint` — PASSED
14. `test_cors_headers` — PASSED
15. `test_herb_catalog_preserves_60_species` — PASSED
16. `test_herb_catalog_search_and_filters` — PASSED
17. `test_herb_catalog_single_lookup` — PASSED
18. `test_herb_families_endpoint` — PASSED
19. `test_image_validation_valid_formats` — PASSED
20. `test_image_validation_rejects_empty_and_corrupt` — PASSED
21. `test_image_validation_rejects_oversize` — PASSED
22. `test_herb_submission_creation_and_isolation` — PASSED
23. `test_herb_submission_admin_review_workflow` — PASSED
24. `test_plant_identification_inference_and_history` — PASSED

---

## 4. Frontend Production Build & Visual Artifacts

The React frontend was built with Vite 6:
```bash
$ npm run build
✓ 1661 modules transformed.
dist/index.html                   0.55 kB │ gzip:  0.38 kB
dist/assets/index-wtd1AUH8.css   40.87 kB │ gzip:  7.10 kB
dist/assets/index-Bn9CTBLp.js   304.10 kB │ gzip: 91.52 kB
✓ built in 832ms
```

### Visual Verification Artifacts (Current Evidence in `docs/screenshots/`):
- [`docs/screenshots/desktop/herbs.png`](../../screenshots/desktop/herbs.png) — Desktop Herb Library capture.
- [`docs/screenshots/desktop/identify.png`](../../screenshots/desktop/identify.png) — Plant Identification Studio capture.
*(Earlier pre-redesign Phase 4 mobile library and broken `desktop_herb_drawer.png` captures were removed during screenshot cleanup.)*

---

## 5. Strict Constraints Audit

- **FloraCure v1.1 Protection:** FloraCure v1.1 remains **100% unmodified** and verified via `git status`.
- **Model Authenticity:** MobileNetV3-Small checkpoint (`best_model.pt`) was copied in strict read-only mode and verified against its canonical SHA-256 checksum. No retraining was executed.
- **Privacy & Authorization:** Cross-user isolation was verified on scan histories and specimen submissions.

---

## 6. Next Phase Recommendation

Phase 4 is complete and ready for user review. Once approved, the project will advance to:
**Phase 5: AI Chatbot, LLM Agent & Safety Guardrails** (integrating Ollama / Gemini botanical reasoning with medical guardrails).
