#!/usr/bin/env python3
"""Generate remaining KrishiNect scaffold files."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def py_header(name: str, purpose: str, resp: str, deps: str, todos: list[str]) -> str:
    todo_block = "\n".join(f"    - {t}" for t in todos)
    return f'''"""
KrishiNect - {name}

Purpose:
    {purpose}

Responsibilities:
    {resp}

Future Dependencies:
    {deps}

TODOs:
{todo_block}
'''

def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(content, encoding="utf-8")
        print("created", path.relative_to(ROOT))
    else:
        print("skip", path.relative_to(ROOT))


# --- Services ---
services = {
    "auth_service.py": ("register/login/token issuance", "auth router", ["Implement farmer/buyer registration", "JWT return"]),
    "farmer_service.py": ("Farmer profile CRUD", "farmers router", ["Profile update", "Dashboard stats aggregation"]),
    "buyer_service.py": ("Buyer profile CRUD", "buyers router", ["Profile update"]),
    "crop_service.py": ("Listing CRUD and search", "crops router", ["Create/edit/delete listing", "Filter and pagination"]),
    "mandi_service.py": ("Mandi price queries", "mandi router", ["State/crop filters", "Historical series API"]),
    "gis_service.py": ("Farm geospatial operations", "maps router", ["Store GeoJSON", "Return FeatureCollection"]),
    "message_service.py": ("Buyer-farmer messaging", "messages router", ["Send/list messages", "Mark read"]),
    "notification_service.py": ("In-app notifications", "notifications router", ["Create/list/mark read"]),
}
for fname, (purpose, deps, todos) in services.items():
    cls = "".join(p.capitalize() for p in fname.replace(".py", "").split("_"))
    content = py_header(f"services/{fname}", purpose, f"Service layer for {purpose}.", deps, todos) + f"""

class {cls}:
    \"\"\"Placeholder service – no business logic yet.\"\"\"

    async def not_implemented(self, *args, **kwargs):
        raise NotImplementedError("Phase 1: implement {fname}")
"""
    write(ROOT / "backend/app/services" / fname, content)

write(ROOT / "backend/app/services/__init__.py", '"""KrishiNect service layer package."""\n')

# --- Routers ---
routers = [
    ("auth.py", "Authentication endpoints", "/register, /login"),
    ("users.py", "User profile endpoints", "/me"),
    ("farmers.py", "Farmer endpoints", "/profile, /stats"),
    ("buyers.py", "Buyer endpoints", "/profile"),
    ("crops.py", "Marketplace crop listings", "CRUD + search"),
    ("mandi.py", "Mandi prices", "/prices"),
    ("maps.py", "GIS farm locations", "/farms"),
    ("messages.py", "Messaging", "/threads"),
    ("notifications.py", "Notifications", "/"),
]
for fname, purpose, endpoints in routers:
    mod = fname.replace(".py", "")
    content = py_header(f"routers/{fname}", purpose, f"HTTP routes: {endpoints}.", f"{mod}_service", ["Define APIRouter", "Wire to service methods"]) + f"""
from fastapi import APIRouter

router = APIRouter()

# TODO: implement endpoints for {mod}
"""
    write(ROOT / "backend/app/routers" / fname, content)
write(ROOT / "backend/app/routers/__init__.py", '"""KrishiNect API routers."""\n')

# --- Middleware ---
for fname, desc in [
    ("auth_middleware.py", "Optional JWT validation on requests"),
    ("logging_middleware.py", "Request/response logging with correlation ID"),
]:
    content = py_header(f"middleware/{fname}", desc, "ASGI middleware", "main.py", ["Register in FastAPI app"]) + """
# TODO: class BaseHTTPMiddleware implementation
"""
    write(ROOT / "backend/app/middleware" / fname, content)
write(ROOT / "backend/app/middleware/__init__.py", '"""HTTP middleware package."""\n')

# --- Utils ---
utils_files = {
    "validators.py": "Shared validation helpers for emails, phones, geo",
    "helpers.py": "Generic string/date helpers",
    "geo_utils.py": "GeoJSON/WKT conversion helpers for PostGIS",
    "pagination.py": "Offset/limit pagination helpers",
}
for fname, desc in utils_files.items():
    content = py_header(f"utils/{fname}", desc, "Pure functions", "services, routers", ["Implement when needed"]) + "\npass  # placeholder\n"
    write(ROOT / "backend/app/utils" / fname, content)
write(ROOT / "backend/app/utils/__init__.py", '"""Shared utilities."""\n')

# --- AI modules ---
ai_modules = [
    "crop_recommendation", "yield_prediction", "price_forecasting",
    "disease_detection", "weather_intelligence", "irrigation_engine", "ai_assistant",
]
for mod in ai_modules:
    title = mod.replace("_", " ").title()
    content = py_header(
        f"ai_modules/{mod}/client.py",
        f"Phase 2 placeholder client for {title}",
        "HTTP adapter to ml-services (no implementation)",
        f"ml-services/{mod.replace('_', '-')}",
        ["Do not implement ML logic", "Add health-check stub only"],
    ) + f'''
class {mod.title().replace("_", "")}Client:
    """Calls external ML service when Phase 2 starts."""

    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = base_url

    async def predict(self, payload: dict) -> dict:
        raise NotImplementedError("Phase 2: integrate {title}")
'''
    write(ROOT / f"backend/app/ai_modules/{mod}/client.py", content)
    write(ROOT / f"backend/app/ai_modules/{mod}/__init__.py", f'"""Phase 2: {title} adapter."""\n')

write(ROOT / "backend/app/ai_modules/__init__.py", '"""Phase 2 AI integration adapters (placeholders only)."""\n')

# --- Alembic ---
write(ROOT / "backend/alembic/env.py", py_header(
    "alembic/env.py", "Alembic migration runtime", "Run migrations against PostGIS DB",
    "database.base, models", ["Configure target_metadata", "Use async or sync engine from settings"],
) + """
# TODO: from alembic import context
# TODO: from app.database.base import Base
# TODO: target_metadata = Base.metadata

def run_migrations_offline() -> None:
    raise NotImplementedError("Configure Alembic env.py")

def run_migrations_online() -> None:
    raise NotImplementedError("Configure Alembic env.py")
""")

write(ROOT / "backend/alembic/versions/.gitkeep", "")
write(ROOT / "backend/alembic/script.py.mako", """\"\"\"Generic Alembic revision template – configure when first migration is added.\"\"\"
""")

# --- Tests ---
write(ROOT / "backend/tests/conftest.py", py_header(
    "tests/conftest.py", "Pytest fixtures", "Shared test client and DB",
    "FastAPI app", ["AsyncClient fixture", "Test DB with PostGIS"],
) + "\n# TODO: pytest fixtures\n")
write(ROOT / "backend/tests/test_health.py", py_header(
    "tests/test_health.py", "Health endpoint smoke test", "CI baseline",
    "main.py", ["Assert GET /health returns 200 when implemented"],
) + """
def test_health_placeholder():
    assert True  # TODO: replace with httpx AsyncClient test
""")

# --- ML services ---
ml_modules = [
    "crop-recommendation", "yield-prediction", "price-forecasting",
    "disease-detection", "weather-intelligence", "irrigation-engine", "ai-assistant",
]
for mod in ml_modules:
    title = mod.replace("-", " ").title()
    arch = f"""# {title} – Architecture (Phase 2 Placeholder)

## Overview
Microservice for {title.lower()} – not implemented in Phase 1.

## Planned Stack
- Python 3.11+, FastAPI inference API
- Scikit-learn / XGBoost / PyTorch as appropriate
- Model artifacts in object storage

## Integration
- Called by `backend/app/ai_modules/{mod.replace('-', '_')}/`
- Auth via internal service token (TBD)

## Data
- Training data under `datasets/`
- Feature pipeline TBD

## TODO
- Define OpenAPI contract
- Add training pipeline
- Add monitoring and drift detection
"""
    placeholder = py_header(
        f"ml-services/{mod}/placeholder.py",
        f"Phase 2 stub for {title}",
        "Document inference entrypoint",
        "backend ai_modules client",
        ["Replace with real model serving"],
    ) + f'''
def run_inference(features: dict) -> dict:
    """Placeholder inference – returns empty recommendation."""
    return {{"status": "not_implemented", "module": "{mod}"}}
'''
    write(ROOT / f"ml-services/{mod}/architecture.md", arch)
    write(ROOT / f"ml-services/{mod}/placeholder.py", placeholder)

# shared ml
write(ROOT / "ml-services/shared/placeholder.py", py_header(
    "ml-services/shared/placeholder.py", "Shared ML utilities", "Common preprocessing",
    "all ml-services modules", ["Feature store client", "Model registry client"],
) + "\ndef not_implemented():\n    raise NotImplementedError('Phase 2')\n")
write(ROOT / "ml-services/shared/architecture.md", "# Shared ML Utilities\n\nCommon preprocessing, metrics, and model loading (Phase 2).\n")

# datasets gitkeep
write(ROOT / "datasets/raw/.gitkeep", "")
write(ROOT / "datasets/processed/.gitkeep", "")

print("Scaffold script complete.")
