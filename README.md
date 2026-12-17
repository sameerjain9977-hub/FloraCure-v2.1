# FloraCure v2.1 — AI-Powered Botanical Intelligence & Herb Garden Platform

[![CI/CD Pipeline](https://github.com/sameerjain/floracure-v2/actions/workflows/ci.yml/badge.svg)](https://github.com/sameerjain/floracure-v2/actions/workflows/ci.yml)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.6-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.3.1-61DAFB.svg?logo=react&logoColor=black)](https://react.dev)
[![Vite](https://img.shields.io/badge/Vite-6.4.6-646CFF.svg?logo=vite&logoColor=white)](https://vitejs.dev)
[![PyTorch](https://img.shields.io/badge/PyTorch-MobileNetV3--Small-EE4C2C.svg?logo=pytorch&logoColor=white)](https://pytorch.org)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB.svg?logo=python&logoColor=white)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

FloraCure v2.1 is a responsive medicinal plant reference and garden application with a 40-class plant image classifier, plant-care guidance, and an optional backend botanical assistant. Assistant responses are educational and are not a substitute for verified plant-health diagnosis.

> **Project Clarification & Botanical Scope:**  
> In FloraCure, the word **"Cure" refers to plant health, diagnosing plant diseases, and providing botanical care guidance** (e.g., resolving leaf spot, powdery mildew, root rot, and nutrient deficiencies). FloraCure does **NOT** provide human medical diagnoses, symptom triage, or medical advice.

---

## Key Features

1. **AI Plant Identification Studio:**
   - 40-class DIMPSAR fine-tuned **MobileNetV3-Small** deep learning model.
   - Deterministic letterbox preprocessing with RGB padding and ImageNet normalization.
   - Top-1 and top-5 probabilistic predictions with class-specific confidence scoring.
   - Full botanical profile resolution across 60 curated medicinal plant species.

2. **Personal Herb Garden Management:**
   - User-isolated herb collections with custom nicknames, quantities, locations, and notes.
   - Care activity logging (watering, fertilizing, pruning, harvesting, repotting, pest control).
   - Dynamic care recurrence scheduling with upcoming and overdue in-app reminder feeds.
   - Authenticated image uploads with secure metadata preservation.

3. **Plant Disease & Health Guidance:**
   - Educational plant pathology symptom-matching engine.
   - Causes, prevention strategies, and recovery guidance for common botanical ailments.
   - Safety guardrails distinguishing botanical care from human medical claims.

4. **Multi-Tier AI Botanical Assistant:**
   - Optional provider architecture: Google Gemini or local Ollama, with deterministic database fallback.
   - Read-only botanical tool calling with strict parameter validation and session context limits.
   - Cross-user session isolation and anti-prompt-injection safeguards.

5. **Security & Administrative Control:**
   - Argon2id password hashing with complexity enforcement.
   - Short-lived JWT access tokens with revocable refresh token pairs.
   - Role-Based Access Control (RBAC) protecting admin review workflows and species management.
   - Zero hardcoded credentials; strict CORS origin allowlists.

---

## Architecture Overview

```
floracure version-2.1/
├── alembic/                 # SQLAlchemy database schema migrations
├── backend/                 # FastAPI REST API application
│   ├── app/
│   │   ├── agent/           # AI Botanical Assistant orchestrator & tools
│   │   ├── api/v1/          # Versioned REST endpoints (auth, herbs, garden, ai, admin)
│   │   ├── core/            # Config, security, logging, error handling
│   │   ├── data/            # Canonical 60-species herb data & DIMPSAR mappings
│   │   ├── database/        # Database session engine & connection lifecycle
│   │   ├── ml/              # MobileNetV3-Small inference engine & checkpoints
│   │   ├── models/          # SQLAlchemy ORM database models
│   │   ├── schemas/         # Pydantic v2 validation schemas
│   │   └── services/        # Business logic services
│   ├── requirements.txt     # Pinned Python dependencies
│   └── tests/               # Backend API, model, and reliability tests
├── docs/                    # Current reports, references, history and screenshots (see docs/README.md)
├── frontend/                # React 18 + Vite SPA client
│   ├── src/
│   │   ├── components/      # Accessible UI components (Navbar, Sidebar, Modals)
│   │   ├── context/         # Auth, Theme, and Notification state providers
│   │   ├── pages/           # Dashboard, Garden, Identify, Diseases, Admin, Settings
│   │   └── services/        # Axios API client
│   ├── package.json         # Exact frontend dependency pins
│   └── package-lock.json    # Reproducible frontend dependency graph
├── scripts/                 # Maintenance and automated CDP verification scripts
├── docker-compose.yml       # Production/development multi-container specification
├── Dockerfile.backend       # Optimized Python 3.12 slim container
├── Dockerfile.frontend      # Multi-stage Node.js build with Nginx reverse proxy
└── .env.example             # Complete environment variable template
```

---

## Quickstart Guide

### Option A: Local Development Setup

#### Prerequisites
- **Python 3.12+**
- **Node.js 20+** and **npm 10+**
- Optional: **Ollama** (for local offline LLM assistant) or a **Google Gemini API key**

#### 1. Backend Setup
```bash
# 1. Clone repository (or navigate to workspace)
cd "floracure version-2.1"

# 2. Create and activate a virtual environment
python3.12 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install backend and test dependencies for local development
pip install -r backend/requirements-dev.txt

# 4. Copy and inspect environment template
cp .env.example .env

# 5. Generate a local JWT signing key directly into .env (the value is not printed)
python -c 'from pathlib import Path; import secrets; p=Path(".env"); s=p.read_text(); p.write_text(s.replace("SECRET_KEY=\"\"", f"SECRET_KEY=\"{secrets.token_urlsafe(48)}\""))'

# 6. Apply database migrations & seed botanical catalog
alembic upgrade head
python -m backend.scripts.seed_herbs

# 7. Create an administrator account (interactive password prompt, zero hardcoded credentials)
python -m backend.scripts.create_admin --email admin@domain.com --full-name "Site Administrator"

# 8. Start backend development server
uvicorn backend.app.main:app --host 0.0.0.0 --port 8001 --reload
```
The FastAPI interactive documentation will be available at [http://127.0.0.1:8001/api/v1/docs](http://127.0.0.1:8001/api/v1/docs).

#### 2. Frontend Setup
```bash
# In a new terminal window
cd "floracure version-2.1/frontend"

# Copy frontend environment template
cp .env.example .env

# Install the lockfile-pinned dependencies and launch Vite dev server
npm ci
npm run dev
```
For same-network device demos, set `frontend/.env` to `VITE_API_BASE_URL=http://<Mac-LAN-IP>:8001/api/v1` and open `http://<Mac-LAN-IP>:5174` (or the Vite port shown in its terminal). Start FastAPI with `--host 0.0.0.0` as above. Administrators signing in at `/login` can access the Admin Dashboard directly at `/admin`.

---

### Option B: Docker Compose Deployment

Run the complete stack with a single command:

```bash
# Supply a unique secret before starting the production-configured stack
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
# Build and launch all services in detached mode
docker compose up -d --build

# View container logs
docker compose logs -f

# Shut down services safely
docker compose down
```

The frontend will be served at `http://localhost:5173` (or `http://localhost:80` when configured for production) with API requests automatically reverse-proxied to the backend container.

For Vercel plus a separately hosted FastAPI backend, including the exact environment variables, CORS setup, migration and admin-bootstrap commands, follow the [deployment guide](docs/DEPLOYMENT.md).

---

## Environment Variables

All configuration is handled through environment variables managed by Pydantic Settings. See [`.env.example`](.env.example) for descriptions.

| Variable | Default | Purpose |
|---|---|---|
| `APP_NAME` | `FloraCure Botanical Intelligence API` | Service display name |
| `ENVIRONMENT` | `development` | Environment mode (`development` / `production`) |
| `DEBUG` | `true` | FastAPI debug mode |
| `DATABASE_URL` | `sqlite:///./floracure_v2.db` | SQLAlchemy connection string (SQLite or PostgreSQL) |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Comma-separated list of allowed frontend origins |
| `SECRET_KEY` | Required | JWT signing key of at least 32 characters generated from a cryptographically secure random source |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | JWT access token lifespan |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token duration |
| `MODEL_CHECKPOINT_PATH` | `backend/app/ml/checkpoints/best_model.pt` | Path to PyTorch model weights |
| `AI_PROVIDER` | `auto` | Assistant strategy (`auto`, `gemini`, `ollama`, `fallback`) |
| `GEMINI_API_KEY` | `""` | Optional Google Gemini API key |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Endpoint for local Ollama daemon |

---

## Machine Learning & Model Checkpoint Management

- **Production Model:** Fine-tuned `MobileNetV3-Small` architecture with 40 target botanical classes.
- **Weights Preservation:** The baseline production checkpoint `backend/app/ml/checkpoints/best_model.pt` is 6.1MB and deliberately tracked in version control to guarantee out-of-the-box offline evaluation, deterministic inference, and CI/CD test execution.
- **Large Dataset Separation:** Raw training datasets (>1GB) and intermediate epoch checkpoints (`*.ckpt`, `*_epoch_*.pt`) are strictly excluded via `.gitignore` and maintained separately in external storage.

---

## Testing & Quality Assurance

FloraCure includes a comprehensive test suite across authentication, role-based authorization, ML inference, botanical catalog invariants, and end-to-end user workflows.

```bash
# Run the automated backend tests
pytest backend/tests/ -v

# Run frontend production build validation
cd frontend && npm run build
```

---

## Phase Implementation Status

- [x] **Phase 0:** Read-Only Audit of v1, Asset Migration Report & Architecture Design.
- [x] **Phase 1:** Project Scaffolding, Environment Config & Health API Verification.
- [x] **Phase 2:** Visual Design System, Layouts & Dashboard.
- [x] **Phase 3:** Database Models, Alembic Migrations & Authentication (JWT + Argon2).
- [x] **Phase 4:** Herb Catalog, Submissions & Plant Identification Flow.
- [x] **Phase 5:** MobileNetV3-Small ML Pipeline, Ollama & Gemini Integration.
- [x] **Phase 6:** Personal Herb Garden, Plant Disease Guidance, Admin Panel & User Settings.
- [x] **Phase 7:** System-Wide Testing, E2E Workflows, Security Hardening & Responsive Verification.
- [x] **Phase 8:** Version Control, GitHub Readiness, CI/CD Workflows & Docker Containerization.
- [ ] **Phase 9:** Production Deployment & Release.

---

## License

This project is licensed under the MIT License — see the LICENSE file for details.
