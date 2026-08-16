"""
Auth-related Pydantic v2 schemas.
Request bodies → validated before reaching service layer.
Response bodies → serialized to JSON.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


# ===========================
# Request Schemas
# ===========================

class SignUpRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class SignInRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    password: str = Field(min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class UpdateProfileRequest(BaseModel):
    full_name: str | None = Field(None, max_length=255)
    phone: str | None = Field(None, max_length=50)
    avatar_url: str | None = Field(None, max_length=500)


# ===========================
# Response Schemas
# ===========================

class ProfileResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    email: str
    full_name: str | None
    avatar_url: str | None
    phone: str | None
    is_active: bool
    email_verified: bool
    created_at: datetime
    updated_at: datetime
    # Role is resolved separately and injected
    role: str = "customer"


class ProfileWithRoleResponse(ProfileResponse):
    """Profile + resolved role for authenticated user endpoints."""
    role: str
    permissions: list[str] = []
