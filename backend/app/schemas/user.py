import re
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, field_validator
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


# Schema for User Login request
class UserLogin(BaseModel):
    email: str
    password: str


# Schema for User Responses (CRITICAL: never returns password hash!)
class UserResponse(UserBase):
    id: str
    is_active: bool
    created_at: datetime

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
