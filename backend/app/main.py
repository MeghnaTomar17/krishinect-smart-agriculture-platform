"""KrishiNect FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.routers import auth, buyers, farmers, users

settings = get_settings()

app = FastAPI(
    title="KrishiNect API",
    description="AI-Powered Agricultural Intelligence Platform – MVP API",
    version="0.1.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)


@app.on_event("startup")
async def on_startup() -> None:
    pass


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


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "krishinect-api"}


app.include_router(auth.router, prefix=f"{settings.API_V1_PREFIX}/auth", tags=["Auth"])
app.include_router(users.router, prefix=f"{settings.API_V1_PREFIX}/users", tags=["Users"])
app.include_router(farmers.router, prefix=f"{settings.API_V1_PREFIX}/farmers", tags=["Farmers"])
app.include_router(buyers.router, prefix=f"{settings.API_V1_PREFIX}/buyers", tags=["Buyers"])
