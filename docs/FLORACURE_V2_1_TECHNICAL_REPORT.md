# FloraCure v2.1 Technical Project Report

## Abstract

FloraCure v2.1 is a React and FastAPI application for medicinal plant reference, image-based identification, user accounts, garden tracking, and an educational botanical assistant. The application retains a 40-class MobileNetV3-Small production checkpoint and contains a separate 60-class experimental data pipeline. The API and database passed local smoke checks, the production frontend build passed, and the frontend dependency audit reports zero vulnerabilities. The 60-class commercial dataset has been partitioned and split with leakage checks enabled, but class counts remain uneven. The local Ollama service was unavailable during this sprint and the requested Qwen test PDF was not present in the inspected project or attachment folders. Qwen and a disease-focused RAG system are therefore not claimed as working features.

## 1. Introduction and Problem Statement

Plant identification and care information is fragmented, while automated image classifiers and language models can provide unsupported or unsafe advice. FloraCure combines a bounded plant classifier with a botanical catalogue and authenticated services. This report records what is implemented and what was verified in the checked-out v2.1 workspace, including constraints that prevent claims of production deployment or reliable AI diagnosis.

## 2. Objectives and Scope

The project provides plant reference and identification features, user-isolated saved scans and chat sessions, garden-management APIs, and a backend provider interface for an optional assistant. This sprint fixed audited frontend dependencies, verified local API startup and classifier inference, and recorded the current dataset and AI integration readiness. It did not train a new model or deploy the application to a public service.

## 3. Existing and Proposed Systems

The existing production classifier recognizes 40 DIMPSAR classes. The proposed extension explores 60-class identification using a separate experimental checkpoint path and separate train/validation/test manifests. The 60-class model is not promoted to production by this project state. Database entries for 60 plants do not imply that the production image model recognizes all 60.

## 4. Architecture and Workflow

```mermaid
flowchart LR
  U[React web client] -->|HTTPS or local API proxy| F[FastAPI]
  F --> A[JWT authentication]
  F --> D[(SQLAlchemy database)]
  F --> I[Image validation and storage]
  I --> M[40-class MobileNetV3-Small]
  F --> B[Botanical assistant coordinator]
  B --> T[Curated herb database tools]
  B -. optional provider .-> O[Ollama or Gemini]
  B --> X[Deterministic fallback]
```

The frontend uses a configurable API base URL. The Docker Nginx configuration proxies `/api/v1/` to FastAPI and serves the SPA fallback. FastAPI mounts API routes under `/api/v1`, checks database connectivity at startup, and serves uploaded assets from its uploads directory.

## 5. Technology Stack

The frontend uses React 18, React Router, Axios, Vite, and Tailwind CSS. The backend uses FastAPI, Pydantic settings, SQLAlchemy, Alembic, and SQLite by default. Image inference uses PyTorch, torchvision, and Pillow. Docker Compose describes frontend and backend containers with persistent database and upload volumes.

## 6. Frontend Implementation and Security

The frontend communicates through Axios services configured by `VITE_API_BASE_URL`, defaulting to the relative `/api/v1` path. Exact dependency pins were updated: React Router DOM 7.18.8, Axios 1.22.0, Vite 6.4.6, and PostCSS 8.5.35. Vite resolves esbuild 0.25.12. React Router required a major-version update because the available patched version was 7.18.8; existing routes were validated by the production build.

The npm audit reports **zero vulnerabilities**. The Vite production build completed successfully. esbuild's package validation/install script was approved; the optional fsevents script was denied. The frontend Dockerfile now uses the lockfile with `npm ci` for reproducible builds.

## 7. Backend and Database

FastAPI routes include authentication, health, herbs, identification, chat, garden, guidance, and submissions. SQLAlchemy provides database sessions, and Alembic migrations define schema changes. Local TestClient smoke requests to `/`, `/api/v1/health`, and `/api/v1/openapi.json` returned HTTP 200. Startup verified SQLite connectivity. Existing test coverage `test_phase7_model_and_reliability.py` passed 7 tests.

The Docker Compose secret placeholder was changed to require a caller-provided `SECRET_KEY`. Deployment still requires review of allowed CORS origins, secret provisioning, persistent volume permissions, and public HTTPS termination. No production deployment was performed.

## 8. Dataset Collection, Licensing, and Preparation

The v2.1 manifests retain source identifiers, original URLs, exact license labels, and contributor attribution. The license partition separates CC0, CC-BY, and CC-BY-SA commercial-compatible records from CC-BY-NC records and quarantines uncertain or unusable asset records. The verified latest commercial split summary reports **874 included images** across 60 classes: 566 train, 169 validation, and 139 test. It excludes 24 oversized images and reports leakage checks passed. Class sizes are uneven, so per-class evaluation is essential.

Collection logs record successes, failed HTTP requests, duplicate rejections, quality rejections, oversized images, and license quarantines. The split is suitable for experimental pipeline validation, but its small and imbalanced classes limit conclusions about generalization.

## 9. Plant Identification Model and Evaluation

The production checkpoint is a 40-class MobileNetV3-Small model. The backend reliability suite verifies the checkpoint/configuration, loads the model in evaluation mode, and exercises deterministic inference with a synthetic image. This is a load/inference smoke test, not an accuracy evaluation. The checkpoint remains 6,379,191 bytes with SHA-256 `ed5e9fac35ae1c974ab5a00e5852f161afe4f29126f93ec333b5ba819df351c4`.

The 60-class trainer writes under an experimental run directory, rejects test data during training, and guards the production checkpoint. No training was started. The split manifest has 566 train, 169 validation, and 139 test rows across 60 classes. Preflight failed: 54 classes have fewer than 20 train images, multiple validation classes have fewer than 3 images, and one row has an unrecognized/missing license version. Independent evaluation on the held-out test images remains unperformed.

## 10. Qwen 3.5 2B Integration

The FastAPI-side Ollama provider is configured for `qwen3.5:2b`, sends the supported `think: false` request field, ignores Ollama's separate `thinking` field, and strips `<think>` tags from user-facing content. Unit tests verify request construction and stripping. Ollama was offline during this work, so no real Qwen generation was run. `QWEN_TEST_RESULT.pdf` was not present in the workspace; the exact original question set could not be retested.

## 11. Retrieval-Augmented Generation

The assistant retrieves attributed passages from the bundled extension knowledge corpus using local BM25-style ranking, injects passages into the provider prompt, and formats references only from retrieved records. For health questions, output validation rejects unsupported claims, ungrounded binomial names, named pathogens absent from evidence, unsafe pesticide/treatment claims, and explicit correction-style output. Rejected output is replaced with cited passage text and uncertainty/follow-up guidance; missing evidence receives a refusal/clarification. The powdery-mildew and yellow lower tomato-leaf queries were exercised through the assistant coordinator using deliberately unsafe mock model output; invented *Fusarium oxysporum* and neem-oil advice were removed. This verifies the local safety path, not Qwen answer quality or the missing PDF's exact five questions.

## 12. Safety and Reliability

The assistant includes safety guardrails and an educational disclaimer. Tool calls are executed server-side with user context. The image service validates image bytes and the classifier accepts RGB images with a fixed preprocessing path. Provider availability is checked and a deterministic fallback exists. Further work should validate every fallback path, add rate limits and request-size limits at the API edge, and test malformed, oversized, and adversarial user inputs.

## 13. Testing Methodology and Results

| Check | Result | Evidence |
|---|---|---|
| npm audit | Not run in this completion pass | No new dependency audit was performed |
| Backend suite | Passed: 93 tests | `venv/bin/python -m pytest backend/tests -q` |
| Frontend production build | Passed | `npm run build`; Vite 6.4.6. Bundle warning: JavaScript chunk is about 504 KB minified. |
| Vercel build configuration | Passed with an example HTTPS API URL; missing URL guard failed as expected | `VERCEL=1 VITE_API_BASE_URL=https://api.example.com/api/v1 npm run build`; `VERCEL=1 npm run build` |
| FastAPI live health endpoint | Passed: HTTP 200, SQLite connected | Local Uvicorn process and `curl /api/v1/health` |
| User/admin authentication and authorization | Passed in suite | Registration/login, role escalation blocked, admin login/RBAC, deactivated-account denial, last-admin protection |
| Upload and identification workflows | Passed in suite | Image upload validation, identification and image path assertions |
| Production classifier | Passed as load/inference smoke only | Checkpoint integrity and deterministic synthetic-image inference; no accuracy score established |
| 60-class trainer preflight | Failed (training correctly blocked) | 54 classes below 20 train samples, validation shortages, one license metadata error |
| Qwen/RAG | Partial local verification | Retrieval tests and unsafe mock-output validation passed; Ollama unavailable and PDF absent |
| Docker image/Compose | Not verified | Docker CLI unavailable in the environment |
| Public deployment | Not performed per instruction | No Git remote or Vercel/backend host deployment authorized/configured |

## 14. Deployment Architecture

Vercel SPA routing is configured, production builds require an HTTPS `VITE_API_BASE_URL` ending in `/api/v1`, and split-origin uploaded image paths resolve against the backend host. `Dockerfile.frontend` accepts that build argument. Compose permits deployment-specific `CORS_ORIGINS`, requires an external `SECRET_KEY`, and persists SQLite data/uploads. The exact environment variables and deployment steps are in [DEPLOYMENT.md](DEPLOYMENT.md). Docker was unavailable, no remote/hosting target was configured, and no deployment was performed.

## 15. Limitations

The 40-class classifier cannot identify the additional 20 catalogue species. The 60-class data remains too sparse and has a license metadata issue, so there is no 60-class model or evaluation result. Ollama was unavailable and the original PDF was not provided; real Qwen generation and the PDF's exact five questions remain unverified. Local frontend builds and backend integration tests pass, but browser verification against public hosting, production migrations/database behavior, container builds, and live deployment connectivity remain outstanding.

## 16. Future Scope

Curate licensed, attributable plant-health references; implement deterministic retrieval with document and passage identifiers; integrate Qwen behind the API only after evaluating the supplied failure cases; test uncertainty, refusal, and attribution with a fixed question set; improve class balance; evaluate the 60-class model independently; and deploy behind HTTPS with managed secrets and a production database.

## 17. Conclusion

FloraCure v2.1 has a working local API, a preserved 40-class inference pipeline, a frontend that builds successfully, and a commercially partitioned experimental 60-class split with leakage checks. Frontend audit findings are cleared. The application is a demonstrable local MVP, but Qwen 3.5 2B integration, disease-focused RAG, independent 60-class evaluation, and verified public deployment remain incomplete. No claims of AI reliability or production deployment are made.

## References

1. FloraCure v2.1 source code, API schemas, and database models in this repository.
2. FloraCure v2.1 dataset manifests and `datasets/metadata/splits_commercial/split_summary.json`.
3. FloraCure v2.1 model checkpoint, inference code, and `backend/app/ml/training_config.json`.
4. npm registry audit report for the frontend lockfile, retrieved during this sprint.
5. Internal test results recorded in Section 13.
