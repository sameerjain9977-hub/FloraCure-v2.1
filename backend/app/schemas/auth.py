from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserRegisterRequest(BaseModel):
    email: EmailStr = Field(..., description="Unique email address")
    password: str = Field(..., min_length=8, description="Minimum 8 characters with upper, lower, and digit")
    full_name: str = Field(..., min_length=2, max_length=100, description="User full name")


class UserLoginRequest(BaseModel):
    email: EmailStr = Field(...)
    password: str = Field(...)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(..., description="Access token expiration window in seconds")


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ForgotPasswordResponse(BaseModel):
    message: str
    reset_token: Optional[str] = None  # Populated only in development mode


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8)


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    is_verified: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseModel):
    message: str


class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8)


class UserPreferenceRequest(BaseModel):
    theme: Optional[str] = Field("system", pattern="^(light|dark|system)$")
    default_llm_provider: Optional[str] = Field("auto")
    email_notifications: Optional[bool] = True
    compact_mode: Optional[bool] = False
    reduced_motion: Optional[bool] = False
    high_contrast: Optional[bool] = False


class UserPreferenceResponse(BaseModel):
    theme: str
    default_llm_provider: str
    email_notifications: bool
    compact_mode: bool
    reduced_motion: bool
    high_contrast: bool
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
