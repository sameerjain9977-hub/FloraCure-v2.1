from pathlib import Path
from typing import List, Union
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """FloraCure v2.1 Application Settings."""

    APP_NAME: str = "FloraCure Botanical Intelligence API"
    APP_VERSION: str = "2.1.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # Database Configuration (supports SQLite for local dev and PostgreSQL for production)
    DATABASE_URL: str = "sqlite:///./floracure_v2.db"
    DB_ECHO: bool = False

    # CORS Configuration
    CORS_ORIGINS: Union[List[str], str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:5175",
        "http://127.0.0.1:5175",
        "http://10.162.123.1:5174",
        "http://10.162.123.1:5175",
        "http://localhost:3000",
    ]
    CORS_ORIGIN_REGEX: Union[str, None] = None

    # Logging
    LOG_LEVEL: str = "INFO"

    # Security & JWT Tokens
    SECRET_KEY: str = Field(..., min_length=32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    PASSWORD_RESET_TOKEN_EXPIRE_MINUTES: int = 15

    # Machine Learning Checkpoint Configuration
    MODEL_CHECKPOINT_PATH: str = "backend/app/ml/checkpoints/best_model.pt"
    MODEL_DISEASE_CHECKPOINT_PATH: str = "backend/app/ml/checkpoints/disease_best_model.pt"
    MODEL_DEVICE: str = "auto"
    HERB_CONFIDENCE_THRESHOLD: float = 0.50
    DISEASE_CONFIDENCE_THRESHOLD: float = 0.50

    # AI Provider Architecture
    AI_PROVIDER: str = "auto"  # 'auto', 'gemini', 'ollama', 'rag', 'fallback'
    GEMINI_API_KEY: Union[str, None] = None
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_FREE_TIER_ONLY: bool = True
    GEMINI_MAX_RPM: int = 10
    GEMINI_MAX_RPD: int = 200
    GEMINI_COOLDOWN_SECONDS_ON_429: int = 120
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen3.5:2b"
    AI_REQUEST_TIMEOUT_SECONDS: int = 15
    AI_MAX_TOOL_CALLS_PER_TURN: int = 5
    AI_MAX_CONTEXT_MESSAGES: int = 15

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            return [i.strip() for i in v.split(",") if i.strip()]
        return v

    @field_validator("SECRET_KEY")
    @classmethod
    def require_high_entropy_secret(cls, value: str) -> str:
        if len(set(value)) < 16:
            raise ValueError("SECRET_KEY must be a high-entropy random value")
        return value

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
        hide_input_in_errors=True,
    )


settings = Settings()
