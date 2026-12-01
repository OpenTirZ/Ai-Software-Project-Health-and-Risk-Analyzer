"""
Pydantic schemas for auth endpoints.
"""
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator
from Backend.auth.normalization import normalize_email


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------

def validate_new_password(value: str) -> str:
    if len(value) < 8:
        raise ValueError("Password must be at least 8 characters.")
    if any(c.isspace() for c in value):
        raise ValueError("Password must not contain spaces or whitespace characters.")
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Password must be at most 72 bytes in UTF-8.")
    return value


class ChangePasswordRequest(BaseModel):
    current_password: SecretStr
    new_password: SecretStr


class SignupRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Full name of the user")
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., min_length=8, description="Password (min 8 characters)")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email_input(cls, v: str) -> str:
        if isinstance(v, str):
            return normalize_email(v)
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        return validate_new_password(v)


class LoginRequest(BaseModel):
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., description="User's password")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email_input(cls, v: str) -> str:
        if isinstance(v, str):
            return normalize_email(v)
        return v


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------

class UserOut(BaseModel):
    id: str
    name: str
    email: str
    role: str
    created_at: str
    email_verified: bool | None = None


class TokenResponse(BaseModel):
    access_token: str = ""
    token_type: str = "bearer"
    user: UserOut
    message: str | None = None


class MessageResponse(BaseModel):
    message: str


class VerifyEmailRequest(BaseModel):
    token: str = Field(..., min_length=1, description="Verification JWT token")


class ResendVerificationRequest(BaseModel):
    email: EmailStr = Field(..., description="User's registered email address")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email_input(cls, v: str) -> str:
        if isinstance(v, str):
            return normalize_email(v)
        return v


# ---------------------------------------------------------------------------
# Password Reset schemas
# ---------------------------------------------------------------------------

class ForgotPasswordRequest(BaseModel):
    email: EmailStr = Field(..., description="User's registered email address")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email_input(cls, v: str) -> str:
        if isinstance(v, str):
            return normalize_email(v)
        return v


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=1, description="Password reset JWT token")
    new_password: str = Field(..., min_length=8, description="New password (min 8 characters)")

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        return validate_new_password(v)


# ---------------------------------------------------------------------------
# OTP Authentication schemas
# ---------------------------------------------------------------------------

class OTPRequest(BaseModel):
    email: EmailStr = Field(..., description="User's email address")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email_input(cls, v: str) -> str:
        if isinstance(v, str):
            return normalize_email(v)
        return v


class OTPVerifyRequest(BaseModel):
    email: EmailStr = Field(..., description="User's email address")
    code: str = Field(..., min_length=6, max_length=6, description="6-digit OTP code")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email_input(cls, v: str) -> str:
        if isinstance(v, str):
            return normalize_email(v)
        return v

    @field_validator("code")
    @classmethod
    def validate_code(cls, v: str) -> str:
        if isinstance(v, str):
            v = v.strip()
            if not v.isdigit() or len(v) != 6:
                raise ValueError("OTP code must be exactly 6 numeric digits.")
        return v


class OTPResponse(BaseModel):
    message: str
    email: str


# ---------------------------------------------------------------------------
# Notification preferences schemas
# ---------------------------------------------------------------------------

class NotificationPreferences(BaseModel):
    model_config = ConfigDict(extra="forbid")

    high_risk_threshold: bool = True
    weekly_digest: bool = True


class NotificationPreferencesUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    high_risk_threshold: bool | None = None
    weekly_digest: bool | None = None
