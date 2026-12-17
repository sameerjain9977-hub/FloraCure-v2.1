# FloraCure — Database Schema Reference

> **Status:** Schema design reference. The v2.0 text includes historical claims about PostgreSQL testing that are not supported by the current execution record. The current migration files and [v2.1 technical report](../FLORACURE_V2_1_TECHNICAL_REPORT.md) are authoritative for implementation and verification status.

## 1. Relational Entity-Relationship Diagram

```mermaid
erDiagram
    User ||--o{ IdentificationHistory : owns
    User ||--o{ HerbSubmission : submits
    User ||--o{ ChatSession : initiates
    User ||--o| UserPreference : configures
    User ||--o{ PasswordResetToken : requests
    ChatSession ||--o{ ChatMessage : contains
    Herb ||--o{ HerbImage : has
    Herb ||--o{ IdentificationHistory : matches

    User {
        uuid id PK
        string email UK
        string hashed_password
        string full_name
        string role
        boolean is_active
        boolean is_verified
        datetime created_at
        datetime updated_at
    }

    UserPreference {
        uuid id PK
        uuid user_id FK, UK
        string theme
        string default_llm_provider
        boolean email_notifications
        datetime updated_at
    }

    PasswordResetToken {
        uuid id PK
        uuid user_id FK
        string token_hash UK
        datetime expires_at
        boolean used
        datetime created_at
    }

    Herb {
        integer id PK
        string common_name UK
        string scientific_name
        string family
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
        uuid id PK
        integer herb_id FK
        string file_path
        string caption
        string attribution
        string license
        boolean is_primary
        datetime created_at
    }

    IdentificationHistory {
        uuid id PK
        uuid user_id FK
        integer herb_id FK
        string predicted_label
        string scientific_name
        float confidence
        json top_predictions
        string image_path
        string thumbnail_path
        datetime created_at
    }

    HerbSubmission {
        uuid id PK
        uuid user_id FK
        string proposed_name
        string scientific_name
        string image_path
        text user_notes
        string status
        text admin_feedback
        uuid reviewed_by FK
        datetime reviewed_at
        datetime created_at
    }

    ChatSession {
        uuid id PK
        uuid user_id FK
        string title
        string provider_used
        datetime created_at
        datetime updated_at
    }

    ChatMessage {
        uuid id PK
        uuid session_id FK
        string sender
        text content
        json tool_invocations
        datetime created_at
    }
```

---

## 2. Table Definitions & Constraints

### 2.1 Table: `users`
- `id`: `UUID`, Primary Key, default UUIDv4.
- `email`: `VARCHAR(255)`, Unique, Not Null, Indexed.
- `hashed_password`: `VARCHAR(255)`, Not Null (Argon2id format).
- `full_name`: `VARCHAR(100)`, Not Null.
- `role`: `VARCHAR(20)`, Default `'user'`, Check (`role IN ('user', 'admin')`).
- `is_active`: `BOOLEAN`, Default `TRUE`.
- `is_verified`: `BOOLEAN`, Default `FALSE`.
- `created_at`: `TIMESTAMP WITH TIME ZONE`, Default UTC now.
- `updated_at`: `TIMESTAMP WITH TIME ZONE`, Default UTC now, auto-updated.

### 2.2 Table: `user_preferences`
- `id`: `UUID`, Primary Key.
- `user_id`: `UUID`, Unique, Foreign Key (`users.id`, `ON DELETE CASCADE`).
- `theme`: `VARCHAR(20)`, Default `'system'`.
- `default_llm_provider`: `VARCHAR(20)`, Default `'gemini'` (Options: `'ollama'`, `'gemini'`).
- `email_notifications`: `BOOLEAN`, Default `TRUE`.
- `updated_at`: `TIMESTAMP WITH TIME ZONE`, Default UTC now.

### 2.3 Table: `password_reset_tokens`
- `id`: `UUID`, Primary Key.
- `user_id`: `UUID`, Foreign Key (`users.id`, `ON DELETE CASCADE`), Indexed.
- `token_hash`: `VARCHAR(255)`, Unique, Not Null, Indexed (SHA-256 hash of single-use URL token).
- `expires_at`: `TIMESTAMP WITH TIME ZONE`, Not Null (15-minute validity window).
- `used`: `BOOLEAN`, Default `FALSE`.
- `created_at`: `TIMESTAMP WITH TIME ZONE`, Default UTC now.

### 2.4 Table: `herbs`
- `id`: `INTEGER`, Primary Key, Autoincrement.
- `common_name`: `VARCHAR(100)`, Unique, Not Null, Indexed.
- `scientific_name`: `VARCHAR(150)`, Indexed.
- `family`: `VARCHAR(100)`, Indexed.
- `description`: `TEXT`, Nullable.
- `traditional_uses`: `TEXT`, Nullable.
- `preparation_methods`: `TEXT`, Nullable.
- `safety_precautions`: `TEXT`, Nullable.
- `contraindications`: `TEXT`, Nullable.
- `gbif_taxon_key`: `VARCHAR(50)`, Nullable.
- `inaturalist_taxon_id`: `VARCHAR(50)`, Nullable.
- `dimpsar_class_id`: `INTEGER`, Unique, Nullable (0-39 for the 40 MobileNetV3 classes).
- `dataset_label`: `VARCHAR(50)`, Nullable.
- `created_at`: `TIMESTAMP WITH TIME ZONE`, Default UTC now.
- `updated_at`: `TIMESTAMP WITH TIME ZONE`, Default UTC now.

### 2.5 Table: `herb_images`
- `id`: `UUID`, Primary Key.
- `herb_id`: `INTEGER`, Foreign Key (`herbs.id`, `ON DELETE CASCADE`), Indexed.
- `file_path`: `VARCHAR(500)`, Not Null.
- `caption`: `VARCHAR(255)`, Nullable.
- `attribution`: `VARCHAR(255)`, Nullable.
- `license`: `VARCHAR(50)`, Default `'CC BY 4.0'`.
- `is_primary`: `BOOLEAN`, Default `FALSE`.
- `created_at`: `TIMESTAMP WITH TIME ZONE`, Default UTC now.

### 2.6 Table: `identification_history`
- `id`: `UUID`, Primary Key.
- `user_id`: `UUID`, Foreign Key (`users.id`, `ON DELETE CASCADE`), Indexed.
- `herb_id`: `INTEGER`, Foreign Key (`herbs.id`, `ON DELETE SET NULL`), Nullable, Indexed.
- `predicted_label`: `VARCHAR(100)`, Not Null.
- `scientific_name`: `VARCHAR(150)`, Nullable.
- `confidence`: `FLOAT`, Not Null (0.000 to 1.000).
- `top_predictions`: `JSON`, Not Null (array of ranked predictions with class_id, label, confidence).
- `image_path`: `VARCHAR(500)`, Not Null.
- `thumbnail_path`: `VARCHAR(500)`, Nullable.
- `created_at`: `TIMESTAMP WITH TIME ZONE`, Default UTC now, Indexed.

### 2.7 Table: `herb_submissions`
- `id`: `UUID`, Primary Key.
- `user_id`: `UUID`, Foreign Key (`users.id`, `ON DELETE CASCADE`), Indexed.
- `proposed_name`: `VARCHAR(100)`, Not Null.
- `scientific_name`: `VARCHAR(150)`, Nullable.
- `image_path`: `VARCHAR(500)`, Not Null.
- `user_notes`: `TEXT`, Nullable.
- `status`: `VARCHAR(20)`, Default `'pending'`, Check (`status IN ('pending', 'approved', 'rejected')`).
- `admin_feedback`: `TEXT`, Nullable.
- `reviewed_by`: `UUID`, Foreign Key (`users.id`, `ON DELETE SET NULL`), Nullable.
- `reviewed_at`: `TIMESTAMP WITH TIME ZONE`, Nullable.
- `created_at`: `TIMESTAMP WITH TIME ZONE`, Default UTC now, Indexed.

### 2.8 Table: `chat_sessions`
- `id`: `UUID`, Primary Key.
- `user_id`: `UUID`, Foreign Key (`users.id`, `ON DELETE CASCADE`), Indexed.
- `title`: `VARCHAR(200)`, Default `'New Botanical Consultation'`.
- `provider_used`: `VARCHAR(50)`, Default `'gemini'`.
- `created_at`: `TIMESTAMP WITH TIME ZONE`, Default UTC now.
- `updated_at`: `TIMESTAMP WITH TIME ZONE`, Default UTC now, Indexed.

### 2.9 Table: `chat_messages`
- `id`: `UUID`, Primary Key.
- `session_id`: `UUID`, Foreign Key (`chat_sessions.id`, `ON DELETE CASCADE`), Indexed.
- `sender`: `VARCHAR(20)`, Not Null, Check (`sender IN ('user', 'assistant', 'system')`).
- `content`: `TEXT`, Not Null.
- `tool_invocations`: `JSON`, Nullable (array of `{tool_name, arguments, result}`).
- `created_at`: `TIMESTAMP WITH TIME ZONE`, Default UTC now, Indexed.

---

## 3. Migration Strategy
- SQLAlchemy 2 declarative base with unified metadata.
- Managed by Alembic with strict versioning (`alembic revision --autogenerate`).
- Migration scripts tested against disposable SQLite test databases during unit tests and PostgreSQL during CI.
