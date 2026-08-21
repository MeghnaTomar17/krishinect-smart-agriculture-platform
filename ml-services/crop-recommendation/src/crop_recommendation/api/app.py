"""ASGI application factory for the standalone crop inference service."""

from __future__ import annotations

import logging
import math
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from crop_recommendation.config import get_settings
from crop_recommendation.inference.service import CropRecommendationService

from .routes import router


def _json_safe(value: object) -> object:
    """Convert non-finite validation inputs so an error response remains valid JSON."""

    if isinstance(value, float) and not math.isfinite(value):
        return "non-finite number"
    if isinstance(value, BaseException):
        return str(value)
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, tuple):
        return [_json_safe(item) for item in value]
    return value


def create_app(artifact_dir: Path | None = None) -> FastAPI:
    """Create an app that validates and loads its artifact exactly once per startup."""

    selected_artifact_dir = Path(artifact_dir) if artifact_dir is not None else get_settings().model_artifact_dir
    service = CropRecommendationService(selected_artifact_dir)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        logging.getLogger(__name__).info("Starting crop recommendation inference service")
        service.load()
        yield

    app = FastAPI(
        title="KrishiNect Crop Recommendation Inference",
        version="1.0.0",
        description="Standalone inference API for the validated packaged crop model.",
        lifespan=lifespan,
    )
    app.state.inference_service = service

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_: Request, error: RequestValidationError) -> JSONResponse:
        """Return controlled 422 JSON even when clients send NaN/infinity literals."""

        return JSONResponse(status_code=422, content={"detail": _json_safe(error.errors())})

    app.include_router(router)
    return app


app = create_app()
