"""
KrishiNect - Application Entry Point (main.py)

Purpose:
    Bootstrap the FastAPI application, register routers, middleware, and lifecycle hooks.

Responsibilities:
    - Create FastAPI app instance
    - Include API routers under a versioned prefix
    - Configure CORS, exception handlers, and startup/shutdown events

Future Dependencies:
    - All routers in app/routers/
    - core.config.Settings for environment-driven configuration
    - database.session for DB connectivity on startup

TODOs:
    - Wire router includes when endpoints are implemented
    - Add health check and readiness probes for Kubernetes/Docker
    - Register OpenAPI tags and security schemes for JWT
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# TODO: Import routers when Phase 1 endpoints are implemented
# from app.routers import auth, users, farmers, buyers, crops, mandi, maps, messages, notifications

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
    """Initialize database connections and external clients."""
    # TODO: await init_db() or verify connectivity
    pass


@app.on_event("shutdown")
async def on_shutdown() -> None:
    """Gracefully close database pools and clients."""
    # TODO: dispose engine / close connections
    pass


# CORS – configure allowed origins from Settings in Phase 1
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Liveness probe for load balancers and Docker."""
    return {"status": "ok", "service": "krishinect-api"}


# TODO: app.include_router(auth.router, prefix="/api/v1/auth", tags=["Auth"])
# TODO: app.include_router(users.router, prefix="/api/v1/users", tags=["Users"])
# TODO: app.include_router(farmers.router, prefix="/api/v1/farmers", tags=["Farmers"])
# TODO: app.include_router(buyers.router, prefix="/api/v1/buyers", tags=["Buyers"])
# TODO: app.include_router(crops.router, prefix="/api/v1/crops", tags=["Crops"])
# TODO: app.include_router(mandi.router, prefix="/api/v1/mandi", tags=["Mandi"])
# TODO: app.include_router(maps.router, prefix="/api/v1/maps", tags=["GIS"])
# TODO: app.include_router(messages.router, prefix="/api/v1/messages", tags=["Messages"])
# TODO: app.include_router(notifications.router, prefix="/api/v1/notifications", tags=["Notifications"])
