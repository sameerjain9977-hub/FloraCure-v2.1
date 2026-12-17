# FloraCure — System Architecture Design Reference

> **Status:** Historical v2.0 design specification. Some elements in the diagrams (including the rate-limiting middleware, frontend libraries, and PostgreSQL deployment) describe intended architecture and are not verified as implemented in v2.1. For current behavior and limitations, see the [v2.1 technical report](../FLORACURE_V2_1_TECHNICAL_REPORT.md).

## 1. Architectural Philosophy & Principles
This design describes a modular botanical intelligence platform and its intended separation of concerns:
- **Separation of Concerns:** Business logic is decoupled from database drivers, API transports, and external LLM/ML backends.
- **Strict Authorization & User Isolation:** All private records (scans, chats, preferences, submissions) require authenticated token ownership verification at the service and database layer.
- **Provider-Independent AI Orchestration:** Standardized interfaces for local (Ollama) and cloud (Gemini) LLM providers with sandboxed, authenticated tool execution.
- **Deterministic Inference Pipeline:** PyTorch MobileNetV3-Small is loaded once as an inference singleton with exact letterboxing and verification.

---

## 2. High-Level System Architecture

```mermaid
graph TD
    subgraph Frontend ["Client Layer (React 18/19 + Vite + Tailwind + shadcn/ui)"]
        UI_Nav[Responsive Navigation / App Shell]
        UI_Dash[Dashboard & Quick Scan]
        UI_Ident[Plant Identification Studio]
        UI_Ency[Herb Encyclopedia & Details]
        UI_Agent[AI Botanical Agent Chat]
        UI_Disease[Educational Disease Guidance]
        UI_Admin[Admin Review Panel]
        UI_State[Auth Context & API Client Axios]
    end

    subgraph API_Gateway ["FastAPI Versioned REST Gateway (/api/v1)"]
        MW_Cors[CORS Middleware]
        MW_Auth[JWT Auth Bearer & Cookie Extraction]
        MW_Rate[Rate Limiting Middleware]
        MW_Error[Unified Error Handler]
    end

    subgraph Backend_Services ["FastAPI Service Layer"]
        Auth_Service[Authentication & Password Service Argon2id]
        User_Service[User & Role Management Service]
        Herb_Service[Herb Catalog & Search Service]
        Ident_Service[Plant Identification Service]
        Agent_Service[Botanical Agent Orchestrator]
        Subm_Service[Herb Submissions Service]
    end

    subgraph AI_ML_Engine ["AI & Machine Learning Engine"]
        ML_Singleton[MobileNetV3-Small Inference Engine]
        ML_Preproc[Pillow Letterbox & Normalization Pipeline]
        Agent_Tools[Authenticated Tool Registry]
        LLM_Ollama[Ollama Local Provider Adapter]
        LLM_Gemini[Google Gemini API Cloud Adapter]
    end

    subgraph Data_Storage ["Persistence & Storage Layer"]
        DB_SQLAlchemy[(SQLAlchemy 2.0 ORM + Alembic)]
        DB_PostgreSQL[(PostgreSQL 16 / SQLite Dev)]
        FS_Uploads[Secured File Upload Storage]
    end

    UI_State -->|REST HTTPS / JSON| MW_Auth
    MW_Auth --> Backend_Services
    Backend_Services --> DB_SQLAlchemy
    Ident_Service --> ML_Singleton
    ML_Singleton --> ML_Preproc
    Agent_Service --> Agent_Tools
    Agent_Tools --> Herb_Service
    Agent_Tools --> Ident_Service
    Agent_Service --> LLM_Ollama
    Agent_Service --> LLM_Gemini
    Ident_Service --> FS_Uploads
    DB_SQLAlchemy --> DB_PostgreSQL
```

---

## 3. Core Subsystems

### 3.1 Frontend Subsystem (`frontend/`)
- **Technology:** React, Vite, Tailwind CSS, Lucide React, React Router, Axios, Recharts.
- **Visual Identity:** Premium botanical palette: deep evergreen (`#1B4332`), sage green (`#52B788`), warm ivory neutral background (`#F9F9F6`), charcoal typography (`#2D3748`).
- **State & Route Protection:**
  - `AuthContext`: Centralized JWT token state, user profile, and role-based permissions (`admin`, `user`).
  - `ProtectedRoute`: Route guard restricting unauthorized access and redirecting to login.
  - `AdminRoute`: Route guard verifying administrator role before rendering admin views.

### 3.2 Backend Subsystem (`backend/`)
- **Technology:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic.
- **Layered Structure:**
  - `api/v1/`: Versioned route controllers handling HTTP status codes, request serialization, and response schemas.
  - `core/`: Application settings, security utilities (Argon2 password hashing, JWT creation/verification), logging, and database engine lifecycle.
  - `models/`: SQLAlchemy 2 declarative entity models.
  - `schemas/`: Pydantic models for strict input validation and output filtering.
  - `services/`: Business logic implementations.
  - `ml/`: Model loading, letterbox transform, and PyTorch inference pipeline.
  - `agent/`: LLM provider abstraction and tool registry.

### 3.3 Machine Learning Subsystem
- **Model:** MobileNetV3-Small (40-class DIMPSAR fine-tuned).
- **Execution:** Singleton pattern loaded at FastAPI application startup into CPU or Apple Silicon MPS device.
- **Safety:** Pillow verifies image bytes before decoding; files exceeding 5 MB or unapproved MIME types (`image/jpeg`, `image/png`, `image/webp`) are rejected with HTTP 400/415.

### 3.4 AI Botanical Agent Subsystem
- **Provider Interface:** `AIBotanicalProvider` abstract base class defining `generate_chat_response(...)`.
- **Implementations:**
  - `OllamaProvider`: Connects to local Ollama instance (configurable host/model, e.g., `llama3.2` or `mistral`).
  - `GeminiProvider`: Connects to Google Gemini API using server-side API keys.
  - `DeterministicFallbackProvider`: Rule-based botanical engine ensuring high availability when no LLM provider is active.
- **Tool Registry (`AgentToolRegistry`):**
  - All tools are explicitly declared with Pydantic parameter schemas.
  - Tools execute with the authenticated user's session context:
    - `search_herbs(query)`
    - `get_herb_details(herb_id)`
    - `get_user_scan_history(limit)` (scoped strictly to `current_user.id`)
    - `explain_identification(prediction, confidence)`
    - `get_cultivation_guide(herb_name)`
    - `get_educational_disease_guidance(symptom_description)`
