# FloraCure v2.1 — Phase 3 Completion Report

## Executive Summary
Phase 3 (Database, Migrations & Authentication) has been implemented and verified. FloraCure v2.1 now features:
1. **SQLAlchemy 2 Relational Models:** Comprehensive normalized entities for Users, Roles, Preferences, Reset Tokens, Refresh Tokens, Herbs, Herb Images, Identification History, Submissions, Chat Sessions, and Chat Messages.
2. **Alembic Database Migrations:** Fully configured Alembic migration environment with initial baseline revision (`a45be00eef57`). Upgrades, complete downgrades, and re-upgrades verified on clean databases.
3. **Argon2id Password Security:** Enterprise-grade password hashing using `argon2-cffi` (time cost: 3, memory cost: 64MB, parallelism: 4). Zero plaintext storage.
4. **JWT Authentication & Token Lifecycle:** Short-lived access tokens (30 minutes), refresh tokens (7 days) with cryptographically hashed storage, automated rotation, reuse detection & revocation, and secure logout.
5. **Authentication REST API:** 7 endpoints implemented and verified under `/api/v1/auth/` (`register`, `login`, `refresh`, `logout`, `me`, `forgot-password`, `reset-password`).
6. **Authorization & Cross-User Data Isolation:** Backend dependencies (`get_current_user`, `get_current_active_user`, `get_current_admin`) enforcing resource ownership at the query level.
7. **Frontend Authentication Flows:** Complete views for Login, Registration, Forgot Password, and Reset Password wired to `AuthContext` with transparent Axios token refresh and protected route guards.
8. **Automated Test Suite:** 14 automated tests passing in 0.78s (zero failures, zero warnings), including multi-user cross-tenant isolation proofs.

---

## 1. Files Created and Modified

### 1.1 Backend Files Created in Phase 3
- `backend/app/models/base.py` — SQLAlchemy `DeclarativeBase`, custom platform-independent `GUID` type decorator, and `TimestampMixin`.
- `backend/app/models/user.py` — `User`, `UserPreference`, `PasswordResetToken`, `RefreshToken` models with indexes and cascades.
- `backend/app/models/herb.py` — `Herb` (catalog taxonomy) and `HerbImage` models.
- `backend/app/models/identification.py` — `IdentificationHistory` model with user ownership foreign keys.
- `backend/app/models/submission.py` — `HerbSubmission` model for community herb proposals.
- `backend/app/models/chat.py` — `ChatSession` and `ChatMessage` models with user isolation foreign keys.
- `backend/app/models/__init__.py` — Package barrel export.
- `backend/app/core/security.py` — Argon2id password hashing, validation, SHA-256 token hashing, JWT access/refresh token generation and decoding.
- `backend/app/schemas/auth.py` — Pydantic v2 schemas (`UserRegisterRequest`, `UserLoginRequest`, `TokenResponse`, `RefreshTokenRequest`, `ForgotPasswordRequest`, `ResetPasswordRequest`, `UserResponse`, `MessageResponse`).
- `backend/app/api/deps.py` — Reusable security dependencies (`get_current_user`, `get_current_active_user`, `get_current_admin`).
- `backend/app/api/v1/endpoints/auth.py` — Route handlers for all 7 authentication endpoints.
- `backend/tests/test_auth_and_security.py` — 11 automated security tests covering registration, login, rotation, reuse rejection, reset expiry, admin auth, and cross-user isolation.
- `alembic.ini` — Alembic environment configuration file.
- `alembic/env.py` — Custom migration runner importing Base metadata and enforcing `render_as_batch=True`.
- `alembic/script.py.mako` — Migration template including GUID imports.
- `alembic/versions/a45be00eef57_initial_flora_cure_v2_baseline.py` — Initial baseline migration creating all 10 tables.

### 1.2 Frontend Files Created in Phase 3
- `frontend/src/services/auth.js` — Axios authentication client with transparent 401 token refresh interceptor.
- `frontend/src/context/AuthContext.jsx` — React Context managing authenticated user state, login, registration, and logout.
- `frontend/src/components/auth/RouteGuards.jsx` — `ProtectedRoute`, `GuestRoute`, and `AdminRoute` navigation wrappers.
- `frontend/src/pages/auth/LoginPage.jsx` — Sign in interface with error alerts and redirection.
- `frontend/src/pages/auth/RegisterPage.jsx` — Account registration interface with password validation.
- `frontend/src/pages/auth/ForgotPasswordPage.jsx` — Password recovery interface with development token display.
- `frontend/src/pages/auth/ResetPasswordPage.jsx` — New password confirmation interface with token validation.
- [`docs/screenshots/auth/login.png`](../../screenshots/auth/login.png) — Current Headless Chrome screenshot of Login view *(Phase 3 pre-redesign login/register snapshots were removed during cleanup)*.
- `docs/development-history/phase-reports/PHASE_3_REPORT.md` — This formal completion report.

### 1.3 Files Modified
- `backend/requirements.txt` — Added `alembic`, `argon2-cffi`, `pyjwt`, `cryptography`, `email-validator`.
- `backend/app/core/config.py` — Added `SECRET_KEY`, `JWT_ALGORITHM`, token expiry settings.
- `backend/app/api/v1/router.py` — Mounted `auth.router` under `/auth`.
- `frontend/src/App.jsx` — Added `AuthProvider` wrapper, guest auth routes, and protected shell routes.
- `frontend/src/components/navigation/TopNavbar.jsx` — Added dynamic user avatar, role label, and sign out confirmation dialog.
- `DEVELOPMENT_STATUS.md` — Updated project status and phase ledger.

---

## 2. Database Models and Schema Relationships

```mermaid
erDiagram
    User ||--o| UserPreference : has
    User ||--o{ PasswordResetToken : requests
    User ||--o{ RefreshToken : holds
    User ||--o{ IdentificationHistory : owns
    User ||--o{ HerbSubmission : submits
    User ||--o{ ChatSession : initiates
    ChatSession ||--o{ ChatMessage : contains
    Herb ||--o{ HerbImage : contains
    Herb ||--o{ IdentificationHistory : references

    User {
        string id PK "GUID"
        string email UK "Indexed"
        string hashed_password "Argon2id"
        string full_name
        string role "user | admin"
        boolean is_active
        boolean is_verified
        datetime created_at
        datetime updated_at
    }

    RefreshToken {
        string id PK "GUID"
        string user_id FK
        string token_hash UK "SHA-256"
        datetime expires_at
        boolean revoked
        datetime created_at
    }

    PasswordResetToken {
        string id PK "GUID"
        string user_id FK
        string token_hash UK "SHA-256"
        datetime expires_at
        boolean used
        datetime created_at
    }

    UserPreference {
        string id PK "GUID"
        string user_id FK, UK
        string theme
        string default_llm_provider
        boolean email_notifications
        boolean compact_mode
        boolean reduced_motion
        boolean high_contrast
        datetime updated_at
    }

    Herb {
        integer id PK "Autoincrement"
        string common_name UK "Indexed"
        string scientific_name "Indexed"
        string family "Indexed"
        text description
        text traditional_uses
        text preparation_methods
        text safety_precautions
        text contraindications
        string gbif_taxon_key
        string inaturalist_taxon_id
        integer dimpsar_class_id UK
        string dataset_label
        datetime created_at
        datetime updated_at
    }

    HerbImage {
        string id PK "GUID"
        integer herb_id FK
        string file_path
        string caption
        string attribution
        string license
        boolean is_primary
        datetime created_at
    }

    IdentificationHistory {
        string id PK "GUID"
        string user_id FK "Indexed"
        integer herb_id FK
        string predicted_label
        string scientific_name
        float confidence
        json top_predictions
        string image_path
        string thumbnail_path
        datetime created_at "Indexed"
    }

    HerbSubmission {
        string id PK "GUID"
        string user_id FK "Indexed"
        string proposed_name
        string scientific_name
        string image_path
        text user_notes
        string status "Indexed"
        text admin_feedback
        string reviewed_by FK
        datetime reviewed_at
        datetime created_at "Indexed"
    }

    ChatSession {
        string id PK "GUID"
        string user_id FK "Indexed"
        string title
        string provider_used
        datetime created_at
        datetime updated_at
    }

    ChatMessage {
        string id PK "GUID"
        string session_id FK "Indexed"
        string sender "user | assistant | system"
        text content
        json tool_invocations
        datetime created_at "Indexed"
    }
```

---

## 3. Database Migration Details (Alembic)
- **Environment:** Configured in `alembic/` with dynamic database URL loading and `render_as_batch=True` for seamless SQLite and PostgreSQL support.
- **Baseline Migration:** `a45be00eef57_initial_flora_cure_v2_baseline.py`
- **Verification Tests Performed:**
  1. `alembic upgrade head` — Created all 10 tables, constraints, and indexes.
  2. `alembic downgrade base` — Safely dropped all tables.
  3. `alembic upgrade head` — Recreated clean schema successfully.

---

## 4. Password Security & Token Decisions
- **Argon2id Hashing:** Configured with `time_cost=3`, `memory_cost=64MB`, and `parallelism=4`.
- **Validation Rules:** Passwords must contain at least 8 characters, an uppercase letter, a lowercase letter, and a digit.
- **Access Tokens:** Signed with HMAC-SHA256 (`HS256`), carrying user ID (`sub`), role (`role`), and token type (`access`). 30-minute validity.
- **Refresh Token Rotation:** Refresh tokens carry a unique UUID `jti`. Stored in the database as a SHA-256 hash. When `/auth/refresh` is called, the old refresh token is revoked and a new refresh token is issued.
- **Token Reuse Detection:** If an already-revoked refresh token is presented, the system detects a token reuse attempt and revokes all active refresh tokens for that user account.
- **Password Reset:** Single-use tokens expire in 15 minutes. Stored as SHA-256 hashes in `password_reset_tokens`. Resetting password automatically revokes all user refresh tokens (session invalidation).

---

## 5. Authentication API Endpoints

| Method | Endpoint | Description | Status Code |
|:---|:---|:---|:---:|
| `POST` | `/api/v1/auth/register` | Creates new user and default preferences | 201 Created |
| `POST` | `/api/v1/auth/login` | Verifies password and returns access & refresh tokens | 200 OK |
| `POST` | `/api/v1/auth/refresh` | Rotates refresh token and issues new access token | 200 OK |
| `POST` | `/api/v1/auth/logout` | Revokes the provided refresh token | 200 OK |
| `GET` | `/api/v1/auth/me` | Returns authenticated user profile | 200 OK |
| `POST` | `/api/v1/auth/forgot-password` | Generates 15-minute single-use reset token | 200 OK |
| `POST` | `/api/v1/auth/reset-password` | Validates token and updates password with Argon2id | 200 OK |

---

## 6. Automated Test Results and Evidence

Executed: `pytest backend/tests/ -v`
```
============================= test session starts ==============================
platform darwin -- Python 3.12.10, pytest-8.3.4, pluggy-1.7.0 -- /Users/sameerjain/Documents/floracure version-2.1/venv/bin/python3.12
cachedir: .pytest_cache
rootdir: /Users/sameerjain/Documents/floracure version-2.1
configfile: pytest.ini
testpaths: backend/tests
plugins: asyncio-0.24.0, anyio-4.16.0
asyncio: mode=Mode.AUTO, default_loop_scope=function
collecting ... collected 14 items

backend/tests/test_auth_and_security.py::test_argon2id_hashing_and_verification PASSED [  7%]
backend/tests/test_auth_and_security.py::test_password_strength_validation PASSED [ 14%]
backend/tests/test_auth_and_security.py::test_successful_registration PASSED [ 21%]
backend/tests/test_auth_and_security.py::test_duplicate_email_rejection PASSED [ 28%]
backend/tests/test_auth_and_security.py::test_successful_and_unsuccessful_login PASSED [ 35%]
backend/tests/test_auth_and_security.py::test_access_token_expiry PASSED [ 42%]
backend/tests/test_auth_and_security.py::test_refresh_token_rotation_and_reuse_rejection PASSED [ 50%]
backend/tests/test_auth_and_security.py::test_logout_and_revocation PASSED [ 57%]
backend/tests/test_auth_and_security.py::test_password_reset_workflow_and_expiry PASSED [ 64%]
backend/tests/test_auth_and_security.py::test_protected_route_and_admin_authorization PASSED [ 71%]
backend/tests/test_auth_and_security.py::test_cross_user_data_isolation PASSED [ 78%]
backend/tests/test_health.py::test_root_endpoint PASSED                  [ 85%]
backend/tests/test_health.py::test_health_endpoint PASSED                [ 92%]
backend/tests/test_health.py::test_cors_headers PASSED                   [100%]

============================== 14 passed in 0.78s ==============================
```

### Cross-User Data Isolation Verification
Test `test_cross_user_data_isolation` generated two independent users (`User Alpha` and `User Beta`). User Alpha created private scans, chat sessions, and submissions. The test proved that:
- User Beta querying their own scans, chats, and submissions received `0` records.
- User Beta querying User Alpha's specific record IDs under user-ownership filters received `None`.
- User Alpha successfully retrieved their own records.

---

## 7. Live Server End-to-End Validation
Live backend server on port 8001 was queried via curl:
1. `POST /api/v1/auth/register` -> Returned 201 Created with new user ID (`940ab1c2-2d87-4b8f-aabf-481a5da1d8d4`).
2. `POST /api/v1/auth/login` -> Returned 200 OK with access token and refresh token.
3. `GET /api/v1/auth/me` with `Authorization: Bearer <token>` -> Returned 200 OK with authenticated user profile.
4. Production build `npm run build` completed in 816ms.

---

## 8. Known Limitations
- Email dispatch for password resets currently outputs tokens in development mode (`settings.ENVIRONMENT == "development"`) for testing purposes. Production SMTP / SendGrid integration can be configured via environment variables.

---

## 9. Next Phase Plan (Phase 4)
Upon user approval, proceed to **Phase 4: Herb Catalog, Submissions & Plant Identification Flow**:
1. Implement verified database seeding for all 40 medicinal herbs from `resolved_species_cache.json`.
2. Build Herb Catalog REST endpoints (`GET /herbs`, `GET /herbs/{id}`, `GET /herbs/search`) with search and family filters.
3. Build Herb Submission workflow (`POST /submissions`, `GET /submissions/my`, admin review).
4. Implement image upload endpoint with Pillow magic byte validation, 5MB limit, and thumbnail generation.
5. Build interactive frontend Herb Library view with search, filters, and herb detail drawer.

---

**Phase 3 is complete. In strict adherence to the project instructions, I am stopping here and awaiting your approval before beginning Phase 4.**
