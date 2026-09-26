"""KrishiNect FastAPI application entry point."""

from pathlib import Path
import math

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.database.migrations import run_migrations
from app.database.seed import seed_mandi_prices
from app.database.session import get_async_session
from app.routers import auth, buyers, crops, farmers, fertilizer_recommendations, mandi, maps, messages, recommendations, users

settings = get_settings()

app = FastAPI(
    title="KrishiNect API",
    description="AI-Powered Agricultural Intelligence Platform – MVP API",
    version="0.2.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)


def _json_safe(value: object) -> object:
    """Keep validation errors JSON serializable for NaN/infinity payloads."""

    if isinstance(value, float) and not math.isfinite(value):
        return "non-finite number"
    if isinstance(value, BaseException):
        return str(value)
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


@app.exception_handler(RequestValidationError)
async def request_validation_error(_: Request, error: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": _json_safe(error.errors())})


@app.on_event("startup")
async def on_startup() -> None:
    run_migrations()
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    async for session in get_async_session():
        await seed_mandi_prices(session)
        break


@app.on_event("shutdown")
async def on_shutdown() -> None:
    pass


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

uploads_path = Path(settings.UPLOAD_DIR)
uploads_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_path)), name="uploads")


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "krishinect-api"}


app.include_router(auth.router, prefix=f"{settings.API_V1_PREFIX}/auth", tags=["Auth"])
app.include_router(users.router, prefix=f"{settings.API_V1_PREFIX}/users", tags=["Users"])
app.include_router(farmers.router, prefix=f"{settings.API_V1_PREFIX}/farmers", tags=["Farmers"])
app.include_router(buyers.router, prefix=f"{settings.API_V1_PREFIX}/buyers", tags=["Buyers"])
app.include_router(crops.router, prefix=f"{settings.API_V1_PREFIX}/crops", tags=["Marketplace"])
app.include_router(mandi.router, prefix=f"{settings.API_V1_PREFIX}/mandi", tags=["Mandi"])
app.include_router(maps.router, prefix=f"{settings.API_V1_PREFIX}/maps", tags=["GIS"])
app.include_router(messages.router, prefix=f"{settings.API_V1_PREFIX}/messages", tags=["Messages"])
app.include_router(recommendations.router, prefix=f"{settings.API_V1_PREFIX}/crop-recommendation", tags=["Crop Recommendation"])
app.include_router(fertilizer_recommendations.router, prefix=f"{settings.API_V1_PREFIX}/fertilizer-recommendation", tags=["Fertilizer Recommendation"])
