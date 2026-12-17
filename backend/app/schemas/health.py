from typing import Optional
from pydantic import BaseModel, Field


class DatabaseStatus(BaseModel):
    connected: bool = Field(..., description="Whether database responded to ping query")
    dialect: str = Field(..., description="Underlying SQL dialect (sqlite or postgresql)")
    latency_ms: float = Field(..., description="Query round-trip latency in milliseconds")
    error: Optional[str] = Field(None, description="Error message if ping failed")


class HealthResponse(BaseModel):
    status: str = Field(..., json_schema_extra={"example": "ok"})
    app_name: str = Field(..., json_schema_extra={"example": "FloraCure Botanical Intelligence API"})
    version: str = Field(..., json_schema_extra={"example": "2.1.0"})
    environment: str = Field(..., json_schema_extra={"example": "development"})
    database: DatabaseStatus
