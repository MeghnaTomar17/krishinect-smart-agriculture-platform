"""Application settings loaded from environment variables."""

from functools import lru_cache
from typing import Optional

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    PROJECT_NAME: str = "KrishiNect"
    API_V1_PREFIX: str = "/api/v1"
    DATABASE_URL: str = "postgresql+asyncpg://krishinect:krishinect@localhost:5432/krishinect"
    JWT_SECRET_KEY: str = "CHANGE_ME_IN_ENV"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    LOG_LEVEL: str = "INFO"
    SRID_DEFAULT: int = 4326
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 5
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

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def sync_database_url(self) -> str:
        return self.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")


@lru_cache
def get_settings() -> Settings:
    return Settings()
