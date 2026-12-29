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
    GOOGLE_OAUTH_ENABLED: bool = False
    GOOGLE_OAUTH_CLIENT_ID: str | None = None
    GOOGLE_OAUTH_CLIENT_SECRET: SecretStr | None = None
    GOOGLE_OAUTH_REDIRECT_URI: str | None = None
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
    ML_DISEASE_DETECTION_URL: str = "http://127.0.0.1:8003"
    ML_YIELD_PREDICTION_URL: str = "http://127.0.0.1:8004"
    ML_IRRIGATION_ENGINE_URL: str = "http://127.0.0.1:8005"
    ML_PRICE_FORECASTING_URL: str = "http://127.0.0.1:8006"
    WEATHER_PROVIDER: Literal["disabled", "open_meteo"] = "disabled"
    WEATHER_PROVIDER_TIMEOUT_SECONDS: float = Field(default=8.0, gt=0, le=30)
    WEATHER_CACHE_TTL_SECONDS: int = Field(default=900, ge=60, le=86400)
    WEATHER_STALE_TTL_SECONDS: int = Field(default=3600, ge=0, le=604800)
    WEATHER_FORECAST_DAYS: int = Field(default=7, ge=1, le=7)
    MANDI_OGD_API_KEY: SecretStr | None = None
    MANDI_SYNC_ENABLED: bool = False
    MANDI_SYNC_PROVIDER: Literal["ogd", "india_api"] = "ogd"
    MANDI_INDIA_API_QUALIFIED: bool = False
    MANDI_INDIA_API_MAX_REQUESTS: int = Field(default=400, ge=1, le=600)
    MANDI_INDIA_API_TIMEOUT_SECONDS: int = Field(default=1800, ge=60, le=3600)
    MANDI_INDIA_API_DELAY_SECONDS: float = Field(default=1.0, ge=1, le=60)
    MANDI_SYNC_TRANSPORT: Literal["curl", "httpx"] = "curl"
    MANDI_SYNC_MAX_ROWS: int = Field(default=20_000, ge=500, le=100_000)
    MANDI_SYNC_MAX_REQUESTS: int = Field(default=40, ge=1, le=200)
    MANDI_SYNC_PAGE_DELAY_SECONDS: float = Field(default=2.0, ge=1, le=60)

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
        if self.GOOGLE_OAUTH_ENABLED:
            origin = self.FRONTEND_BASE_URL.rstrip("/")
            frontend = urlsplit(origin)
            if (not self.GOOGLE_OAUTH_CLIENT_ID or not self.GOOGLE_OAUTH_CLIENT_ID.strip()
                or self.GOOGLE_OAUTH_CLIENT_SECRET is None
                or not self.GOOGLE_OAUTH_CLIENT_SECRET.get_secret_value().strip()
                or not frontend.hostname or frontend.path or frontend.query or frontend.fragment
                or frontend.username or frontend.password or origin not in self.CORS_ORIGINS
                or (frontend.scheme != "https" and not (frontend.scheme == "http" and frontend.hostname in {"localhost", "127.0.0.1"} and self.APP_ENV != "production"))
                or self.GOOGLE_OAUTH_REDIRECT_URI != f"{origin}{self.API_V1_PREFIX}/auth/google/callback"):
                raise ValueError("Google OAuth configuration must use a complete client and exact same-origin callback")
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
