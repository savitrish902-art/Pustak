from typing import List, Union, Literal
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application configuration settings.
    Automatically reads from a `.env` file in the backend directory if present,
    or falls back to default safe development values.
    """
    PROJECT_NAME: str = "PUSTAK API"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = True
    ENABLE_API_DOCS: bool = True

    # Security: In production, override this in the .env file!
    SECRET_KEY: str = "insecure-dev-secret-key-change-me-in-production-12345"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    BOOTSTRAP_ADMIN_EMAIL: str | None = None
    BOOTSTRAP_ADMIN_PASSWORD: str | None = None
    FRONTEND_BASE_URL: str = "http://127.0.0.1:5173"
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_FROM: str | None = None
    SMTP_USE_SSL: bool = False
    REQUIRE_VERIFIED_EMAIL: bool = False
    PAYMENT_MODE: Literal["simulated", "razorpay_test"] = "simulated"
    RAZORPAY_TEST_KEY_ID: str | None = None
    RAZORPAY_TEST_KEY_SECRET: str | None = None
    RAZORPAY_TEST_WEBHOOK_SECRET: str | None = None

    # Database: Defaults to SQLite for instant local development.
    # Set to postgresql+psycopg2://postgres:password@localhost:5432/pustak_db when PostgreSQL is installed.
    DATABASE_URL: str = "sqlite:///./pustak.db"

    # CORS: Allowed origins for frontend communication
    BACKEND_CORS_ORIGINS: Union[List[str], str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, list):
            return v
        return []

    @field_validator("SECRET_KEY")
    @classmethod
    def reject_default_secret_in_production(cls, value: str, info):
        if not info.data.get("DEBUG", True) and (value.startswith("insecure-dev-") or len(value) < 32):
            raise ValueError("Set a random SECRET_KEY of at least 32 characters when DEBUG is disabled.")
        return value

    @model_validator(mode="after")
    def require_production_secret(self):
        if not self.DEBUG and (self.SECRET_KEY.startswith("insecure-dev-") or len(self.SECRET_KEY) < 32):
            raise ValueError("Set a random SECRET_KEY of at least 32 characters when DEBUG is disabled.")
        if self.PAYMENT_MODE == "razorpay_test" and not (
            self.RAZORPAY_TEST_KEY_ID and self.RAZORPAY_TEST_KEY_ID.startswith("rzp_test_") and
            self.RAZORPAY_TEST_KEY_SECRET and self.RAZORPAY_TEST_WEBHOOK_SECRET
        ):
            raise ValueError("Razorpay test mode requires test keys and a webhook secret.")
        return self

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()
