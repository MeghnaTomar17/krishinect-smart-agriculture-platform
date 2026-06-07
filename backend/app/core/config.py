"""
KrishiNect - core/config.py

Purpose:
    Centralized application settings loaded from environment variables.

Responsibilities:
    - Database URL, JWT secrets, CORS origins, logging level
    - Feature flags for optional modules

Future Dependencies:
    - Used by database/session.py, security.py, main.py
    - ml-services URLs when AI gateways are enabled

TODOs:
    - Implement pydantic-settings BaseSettings with validation
    - Add PostGIS connection parameters and pool sizing
"""

from functools import lru_cache
from typing import Optional


class Settings:
    """Placeholder settings container. Replace with pydantic-settings in Phase 1."""

    PROJECT_NAME: str = "KrishiNect"
    API_V1_PREFIX: str = "/api/v1"
    DATABASE_URL: str = "postgresql+asyncpg://krishinect:krishinect@db:5432/krishinect"
    JWT_SECRET_KEY: str = "CHANGE_ME_IN_ENV"  # noqa: S105
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]
    LOG_LEVEL: str = "INFO"
    # GIS
    SRID_DEFAULT: int = 4326
    # Future AI gateway base URLs
    ML_CROP_RECOMMENDATION_URL: Optional[str] = None
    ML_YIELD_PREDICTION_URL: Optional[str] = None


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    # TODO: load from os.environ / .env via pydantic-settings
    return Settings()
