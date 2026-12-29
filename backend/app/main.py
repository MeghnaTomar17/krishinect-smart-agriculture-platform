"""KrishiNect FastAPI application entry point."""

import logging
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import get_settings
from app.core.dependencies import DbSession
from app.core.errors import (
    http_error_handler,
    request_validation_error_handler,
    unexpected_error_handler,
)
from app.database.session import dispose_engine
from app.routers import admin, analytics, auth, buyers, crops, disease_detection, farmers, fertilizer_recommendations, field_history, fields, google_auth, inquiries, mandi, maps, messages, notifications, predictions, recommendations, regional_intelligence, price_forecasting, users, weather

settings = get_settings()
LOGGER = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Release pooled database connections after request processing stops."""
    try:
        yield
    finally:
        await dispose_engine()

app = FastAPI(
    title="KrishiNect API",
    description="AI-Powered Agricultural Intelligence Platform – MVP API",
    version="0.2.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)


app.add_exception_handler(RequestValidationError, request_validation_error_handler)
app.add_exception_handler(StarletteHTTPException, http_error_handler)
app.add_exception_handler(Exception, unexpected_error_handler)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Has-More", "X-Next-Before-Created-At", "X-Next-Before-Id", "X-Prediction-Record-Id", "X-Prediction-History-Status"],
)


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if request.url.path.startswith(f"{settings.API_V1_PREFIX}/auth/"):
        response.headers.setdefault("Cache-Control", "no-store")
        response.headers.setdefault("Pragma", "no-cache")
    if request.url.path not in {"/api/docs", "/api/redoc", "/api/openapi.json"}:
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
        )
    return response

uploads_path = Path(settings.UPLOAD_DIR)
uploads_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_path)), name="uploads")


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "krishinect-api"}


@app.get("/ready", tags=["Health"])
async def readiness_check(db: DbSession) -> dict[str, str]:
    """Ready only when the database answers. No connection detail is returned."""

    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        LOGGER.error("Readiness check could not reach the database")
        raise HTTPException(status_code=503, detail="Database is unavailable") from None
    return {"status": "ready"}


app.include_router(auth.router, prefix=f"{settings.API_V1_PREFIX}/auth", tags=["Auth"])
app.include_router(google_auth.router, prefix=f"{settings.API_V1_PREFIX}/auth/google", tags=["Auth"])
app.include_router(users.router, prefix=f"{settings.API_V1_PREFIX}/users", tags=["Users"])
app.include_router(farmers.router, prefix=f"{settings.API_V1_PREFIX}/farmers", tags=["Farmers"])
app.include_router(buyers.router, prefix=f"{settings.API_V1_PREFIX}/buyers", tags=["Buyers"])
app.include_router(crops.router, prefix=f"{settings.API_V1_PREFIX}/crops", tags=["Marketplace"])
app.include_router(mandi.router, prefix=f"{settings.API_V1_PREFIX}/mandi", tags=["Mandi"])
app.include_router(weather.router, prefix=f"{settings.API_V1_PREFIX}/weather", tags=["Weather"])
app.include_router(analytics.router, prefix=f"{settings.API_V1_PREFIX}/analytics", tags=["Analytics"])
app.include_router(maps.router, prefix=f"{settings.API_V1_PREFIX}/maps", tags=["GIS"])
app.include_router(fields.farms_router, prefix=f"{settings.API_V1_PREFIX}/farms", tags=["Farms"])
app.include_router(fields.fields_router, prefix=f"{settings.API_V1_PREFIX}/fields", tags=["Fields"])
app.include_router(field_history.router, prefix=f"{settings.API_V1_PREFIX}/fields", tags=["Field History"])
app.include_router(predictions.router, prefix=f"{settings.API_V1_PREFIX}/predictions", tags=["Prediction History"])
app.include_router(inquiries.router, prefix=f"{settings.API_V1_PREFIX}/inquiries", tags=["Purchase Inquiries"])
app.include_router(inquiries.favorites_router, prefix=f"{settings.API_V1_PREFIX}/favorites", tags=["Favorites"])
app.include_router(admin.router, prefix=f"{settings.API_V1_PREFIX}/admin", tags=["Admin"])
app.include_router(admin.reports_router, prefix=f"{settings.API_V1_PREFIX}/reports", tags=["Reports"])
app.include_router(admin.knowledge_router, prefix=f"{settings.API_V1_PREFIX}/knowledge", tags=["Knowledge"])
app.include_router(messages.router, prefix=f"{settings.API_V1_PREFIX}/messages", tags=["Messages"])
app.include_router(notifications.router, prefix=f"{settings.API_V1_PREFIX}/notifications", tags=["Notifications"])
app.include_router(recommendations.router, prefix=f"{settings.API_V1_PREFIX}/crop-recommendation", tags=["Crop Recommendation"])
app.include_router(fertilizer_recommendations.router, prefix=f"{settings.API_V1_PREFIX}/fertilizer-recommendation", tags=["Fertilizer Recommendation"])

app.include_router(disease_detection.router, prefix=f"{settings.API_V1_PREFIX}/disease-detection", tags=["Disease Detection"])

app.include_router(regional_intelligence.yield_router, prefix=f"{settings.API_V1_PREFIX}/yield-prediction", tags=["Historical Yield"] )
app.include_router(regional_intelligence.moisture_router, prefix=f"{settings.API_V1_PREFIX}/irrigation-intelligence", tags=["Soil Moisture"] )
app.include_router(price_forecasting.router, prefix=f"{settings.API_V1_PREFIX}/price-forecasting", tags=["Price Forecasting"])
