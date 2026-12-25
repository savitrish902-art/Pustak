import re
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator
from app.core.config import settings
from app.models.user import UserRole

# Standard RFC-compliant email regex
EMAIL_REGEX = re.compile(r"^[\w\.-]+@[\w\.-]+\.\w+$")


# Shared properties across user schemas
class UserBase(BaseModel):
    email: str
    full_name: str
    phone: Optional[str] = None
    role: UserRole = UserRole.READER
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_REGEX.match(v):
            raise ValueError("Invalid email address format.")
        return v


# Schema for User Registration (requires plain text password)
class UserCreate(UserBase):
    password: str

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters long.")
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 UTF-8 bytes.")
        return v


class PasswordChange(BaseModel):
    current_password: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if len(v) < 8 or len(v.encode("utf-8")) > 72:
            raise ValueError("New password must be at least 8 characters and at most 72 UTF-8 bytes.")
        return v


class PasswordResetRequest(BaseModel):
    email: str = Field(max_length=254)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value):
        value = value.strip().lower()
        if not EMAIL_REGEX.match(value):
            raise ValueError("Invalid email address format.")
        return value


class PasswordResetConfirm(BaseModel):
    token: str = Field(min_length=32, max_length=128)
    new_password: str

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value):
        return PasswordChange.validate_new_password(value)


class EmailVerificationConfirm(BaseModel):
    token: str = Field(min_length=32, max_length=128)


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    full_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)
    address: Optional[str] = Field(default=None, max_length=255)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)

    @field_validator("full_name", "phone", "address", mode="before")
    @classmethod
    def trim_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("full_name")
    @classmethod
    def require_name(cls, value):
        if value is None:
            raise ValueError("Name cannot be null.")
        return value

    @model_validator(mode="after")
    def coordinate_pair(self):
        fields = self.model_fields_set
        if ("latitude" in fields) != ("longitude" in fields):
            raise ValueError("Provide both latitude and longitude.")
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Coordinates must both be set or both be cleared.")
        return self


# Schema for User Login request
class UserLogin(BaseModel):
    email: str
    password: str


# Schema for User Responses (CRITICAL: never returns password hash!)
class UserResponse(UserBase):
    id: str
    is_active: bool
    created_at: datetime
    email_verified_at: Optional[datetime] = None

    @computed_field
    @property
    def email_verification_required(self) -> bool:
        return settings.REQUIRE_VERIFIED_EMAIL and self.email_verified_at is None

    model_config = ConfigDict(from_attributes=True)


# Schema for JWT Authentication Token
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# Schema for decoded JWT token payload
class TokenPayload(BaseModel):
    sub: Optional[str] = None
    role: Optional[str] = None
