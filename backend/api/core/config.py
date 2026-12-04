from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_PLACEHOLDER_SECRETS = {
    "changeme",
    "secret",
    "your-jwt-secret",
    "replace-me",
    "dev-secret",
}


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    ENVIRONMENT: Literal["development", "production"] = "development"

    DATABASE_URL: str
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""

    GROQ_API_KEY: str
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"
    GROQ_MODEL: str

    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    ATTENDANCE_THRESHOLD: int = 75
    MARKS_THRESHOLD: int = 40
    FRONTEND_URL: str
    ALLOWED_ORIGINS: str = ""

    USE_MCP: bool = False
    WEB_CONCURRENCY: int = 1
    TEST_DATABASE_URL: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins(self) -> list[str]:
        origins: list[str] = []
        if self.FRONTEND_URL:
            origins.append(self.FRONTEND_URL.strip())
        if self.ALLOWED_ORIGINS:
            for item in self.ALLOWED_ORIGINS.split(","):
                cleaned = item.strip()
                if cleaned and cleaned != "*" and cleaned not in origins:
                    origins.append(cleaned)
        return origins

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.ENVIRONMENT != "production":
            return self

        errors: list[str] = []
        jwt_val = (self.JWT_SECRET or "").strip()
        if (
            not jwt_val
            or len(jwt_val) < 32
            or jwt_val.lower() in _PLACEHOLDER_SECRETS
        ):
            errors.append(
                "JWT_SECRET must be at least 32 characters and not a placeholder in production."
            )
        if not (self.GROQ_API_KEY or "").strip():
            errors.append("GROQ_API_KEY is required in production.")
        if not (self.DATABASE_URL or "").strip():
            errors.append("DATABASE_URL is required in production.")
        if not (self.FRONTEND_URL or "").strip().startswith("https://"):
            errors.append("FRONTEND_URL must start with https:// in production.")

        if errors:
            raise ValueError("Production configuration error: " + " ".join(errors))
        return self


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
