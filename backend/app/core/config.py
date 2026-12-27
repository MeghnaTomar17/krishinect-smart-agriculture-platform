"""Application settings loaded from environment variables."""

from functools import lru_cache
from typing import Literal, Optional
from urllib.parse import urlsplit

from pydantic import AliasChoices, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    PROJECT_NAME: str = "KrishiNect"
    APP_ENV: Literal["development", "test", "staging", "production"] = "development"
    API_V1_PREFIX: str = "/api/v1"
    DATABASE_URL: str = "postgresql+asyncpg://krishinect:krishinect@localhost:5432/krishinect"
    JWT_SECRET_KEY: str = Field(min_length=32)
    JWT_ALGORITHM: Literal["HS256"] = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=15, ge=1, le=60)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=30, ge=1, le=90)
    AUTH_COOKIE_SECURE: bool = False
    FRONTEND_BASE_URL: str = "http://localhost:5173"
    EMAIL_PROVIDER: Literal["disabled", "smtp", "memory"] = "disabled"
    SMTP_HOST: str | None = None
    SMTP_PORT: int = Field(default=587, ge=1, le=65535)
    SMTP_USERNAME: str | None = None
    SMTP_PASSWORD: SecretStr | None = None
    SMTP_FROM_EMAIL: str | None = None
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    LOG_LEVEL: str = "INFO"
    SRID_DEFAULT: int = 4326
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = Field(default=5, ge=1, le=25)
    ALLOWED_IMAGE_TYPES: list[str] = ["image/jpeg", "image/png", "image/webp"]
    ML_CROP_RECOMMENDATION_URL: str = Field(
        default="http://127.0.0.1:8001",
        validation_alias=AliasChoices("ML_CROP_RECOMMENDATION_URL", "CROP_RECOMMENDATION_SERVICE_URL"),
    )
    ML_FERTILIZER_RECOMMENDATION_URL: str = Field(
        default="http://127.0.0.1:8002",
        validation_alias=AliasChoices("ML_FERTILIZER_RECOMMENDATION_URL", "FERTILIZER_RECOMMENDATION_SERVICE_URL"),
    )
    ML_YIELD_PREDICTION_URL: Optional[str] = None
    WEATHER_PROVIDER: Literal["disabled", "open_meteo"] = "disabled"
    WEATHER_PROVIDER_TIMEOUT_SECONDS: float = Field(default=8.0, gt=0, le=30)
    WEATHER_CACHE_TTL_SECONDS: int = Field(default=900, ge=60, le=86400)
    WEATHER_STALE_TTL_SECONDS: int = Field(default=3600, ge=0, le=604800)
    WEATHER_FORECAST_DAYS: int = Field(default=7, ge=1, le=7)

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            value = [origin.strip() for origin in value.split(",") if origin.strip()]
        if "*" in value:
            raise ValueError("CORS_ORIGINS must list explicit origins; wildcard origins are not allowed")
        return value

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.APP_ENV == "production" and any(
            "localhost" in origin.lower() or "127.0.0.1" in origin
            for origin in self.CORS_ORIGINS
        ):
            raise ValueError("Production CORS_ORIGINS cannot include localhost origins")
        if self.APP_ENV == "production" and any(
            marker in self.DATABASE_URL.lower()
            for marker in ("localhost", "127.0.0.1", "krishinect:krishinect@")
        ):
            raise ValueError("Production DATABASE_URL must use an explicitly configured database")
        if self.APP_ENV == "production":
            frontend = urlsplit(self.FRONTEND_BASE_URL)
            if not self.AUTH_COOKIE_SECURE:
                raise ValueError("Production AUTH_COOKIE_SECURE must be enabled")
            if frontend.scheme != "https" or frontend.netloc not in {
                urlsplit(origin).netloc for origin in self.CORS_ORIGINS
            }:
                raise ValueError("Production FRONTEND_BASE_URL must be HTTPS and listed in CORS_ORIGINS")
            if self.EMAIL_PROVIDER == "memory":
                raise ValueError("The in-memory email provider is test-only")
            if self.EMAIL_PROVIDER == "smtp" and not all(
                (self.SMTP_HOST, self.SMTP_USERNAME, self.SMTP_PASSWORD, self.SMTP_FROM_EMAIL)
            ):
                raise ValueError("SMTP configuration is incomplete")
        return self

    @property
    def sync_database_url(self) -> str:
        return self.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql+psycopg2://")


@lru_cache
def get_settings() -> Settings:
    return Settings()
