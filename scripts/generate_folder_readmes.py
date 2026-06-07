#!/usr/bin/env python3
"""Generate README.md for KrishiNect folders per architecture spec."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FOLDERS: dict[str, dict[str, str]] = {
    "backend/app": {
        "purpose": "Root FastAPI application package.",
        "contains": "main.py, core, database, models, schemas, services, routers, middleware, utils, ai_modules.",
        "responsibilities": "Orchestrate HTTP API and domain layers.",
        "future": "Optional sub-apps, GraphQL, gRPC gateways.",
    },
    "backend/app/core": {
        "purpose": "Cross-cutting application configuration and security primitives.",
        "contains": "config.py, security.py, dependencies.py, constants.py, logging.py.",
        "responsibilities": "Settings, JWT, DI, enums, logging setup.",
        "future": "Feature flags, secrets rotation, telemetry.",
    },
    "backend/app/database": {
        "purpose": "Persistence infrastructure for PostgreSQL and PostGIS.",
        "contains": "session.py, base.py, init_db.py.",
        "responsibilities": "Engine, sessions, base metadata, DB bootstrap.",
        "future": "Read replicas, connection pooling metrics.",
    },
    "backend/app/models": {
        "purpose": "SQLAlchemy ORM entity definitions.",
        "contains": "user, farmer, buyer, crop_listing, crop_category, mandi_price, farm_location, message, notification.",
        "responsibilities": "Map tables and relationships.",
        "future": "Audit tables, event sourcing outbox.",
    },
    "backend/app/schemas": {
        "purpose": "Pydantic request/response DTOs.",
        "contains": "auth, user, farmer, buyer, crop, mandi, map, message schemas.",
        "responsibilities": "API contract validation and serialization.",
        "future": "OpenAPI examples, strict versioning.",
    },
    "backend/app/services": {
        "purpose": "Business logic layer (Phase 1 implementation target).",
        "contains": "auth, farmer, buyer, crop, mandi, gis, message, notification services.",
        "responsibilities": "Orchestrate models, external APIs, and rules.",
        "future": "Domain events, saga patterns for orders.",
    },
    "backend/app/routers": {
        "purpose": "HTTP route handlers (thin controllers).",
        "contains": "auth, users, farmers, buyers, crops, mandi, maps, messages, notifications routers.",
        "responsibilities": "Map endpoints to services, status codes.",
        "future": "Webhooks, admin routes, API v2.",
    },
    "backend/app/middleware": {
        "purpose": "ASGI middleware for cross-cutting HTTP concerns.",
        "contains": "auth_middleware.py, logging_middleware.py.",
        "responsibilities": "Request logging, optional JWT pre-validation.",
        "future": "Rate limit, WAF headers, tracing.",
    },
    "backend/app/utils": {
        "purpose": "Shared pure helpers.",
        "contains": "validators, helpers, geo_utils, pagination.",
        "responsibilities": "Reusable non-domain utilities.",
        "future": "i18n formatters, currency helpers.",
    },
    "backend/app/ai_modules": {
        "purpose": "Phase 2 AI integration adapters inside the monolith API.",
        "contains": "crop_recommendation, yield_prediction, price_forecasting, disease_detection, weather_intelligence, irrigation_engine, ai_assistant.",
        "responsibilities": "HTTP clients and DTO mapping to ml-services (placeholders only).",
        "future": "Circuit breakers, async job submission.",
    },
    "backend/tests": {
        "purpose": "Automated API and service tests.",
        "contains": "conftest.py, test placeholders per module.",
        "responsibilities": "Regression safety for Phase 1 features.",
        "future": "Integration tests with Testcontainers PostGIS.",
    },
    "backend/alembic": {
        "purpose": "Schema migration toolchain.",
        "contains": "env.py, versions/.",
        "responsibilities": "Versioned DDL for PostgreSQL/PostGIS.",
        "future": "Data migrations, zero-downtime deploy patterns.",
    },
    "frontend/public": {
        "purpose": "Static files served as-is by Vite.",
        "contains": "favicon, manifest placeholders.",
        "responsibilities": "Public assets not processed by bundler.",
        "future": "PWA icons, robots.txt.",
    },
    "frontend/src": {
        "purpose": "Application source root.",
        "contains": "pages, components, hooks, services, context, layouts, routes, types, utils.",
        "responsibilities": "UI composition and client-side routing.",
        "future": "Micro-frontends if scale requires.",
    },
    "frontend/src/assets": {
        "purpose": "Bundled static assets.",
        "contains": "images/, icons/, logos/.",
        "responsibilities": "Brand and UI imagery.",
        "future": "SVG sprite system, responsive images.",
    },
    "frontend/src/assets/images": {
        "purpose": "Raster images for UI.",
        "contains": "Placeholder .gitkeep.",
        "responsibilities": "Hero, crop, map imagery.",
        "future": "CDN-backed URLs.",
    },
    "frontend/src/assets/icons": {
        "purpose": "Icon assets.",
        "contains": "Placeholder .gitkeep.",
        "responsibilities": "Navigation and feature icons.",
        "future": "Icon library or SVG components.",
    },
    "frontend/src/assets/logos": {
        "purpose": "KrishiNect brand logos.",
        "contains": "Placeholder .gitkeep.",
        "responsibilities": "Header, auth pages branding.",
        "future": "Dark/light variants.",
    },
    "frontend/src/pages": {
        "purpose": "Route-level page components.",
        "contains": "auth, dashboard, marketplace, mandi, maps, profile, messages, analytics.",
        "responsibilities": "Compose layouts and feature components.",
        "future": "Lazy-loaded code splitting per route.",
    },
    "frontend/src/pages/auth": {
        "purpose": "Authentication pages.",
        "contains": "Login.tsx, Register.tsx.",
        "responsibilities": "Farmer/buyer registration and login UI.",
        "future": "OAuth, OTP login.",
    },
    "frontend/src/pages/dashboard": {
        "purpose": "Role-specific dashboards.",
        "contains": "FarmerDashboard.tsx, BuyerDashboard.tsx.",
        "responsibilities": "Overview stats and quick actions.",
        "future": "Analytics widgets Phase 2.",
    },
    "frontend/src/pages/marketplace": {
        "purpose": "Crop marketplace UI.",
        "contains": "CropListings, CropDetails, CreateListing.",
        "responsibilities": "Browse, view, create listings.",
        "future": "Negotiation, escrow integrations.",
    },
    "frontend/src/pages/mandi": {
        "purpose": "Mandi price intelligence UI.",
        "contains": "MandiPrices.tsx.",
        "responsibilities": "Search/filter state-wise prices.",
        "future": "Charts, forecast overlays.",
    },
    "frontend/src/pages/maps": {
        "purpose": "GIS map views.",
        "contains": "FarmMap.tsx.",
        "responsibilities": "Leaflet farm visualization.",
        "future": "Draw tools, layer toggles.",
    },
    "frontend/src/pages/profile": {
        "purpose": "User profile management.",
        "contains": "Profile.tsx.",
        "responsibilities": "Edit farmer/buyer profile.",
        "future": "KYC, document upload.",
    },
    "frontend/src/pages/messages": {
        "purpose": "Messaging UI.",
        "contains": "Chat.tsx.",
        "responsibilities": "Buyer-farmer conversations.",
        "future": "WebSocket real-time.",
    },
    "frontend/src/pages/analytics": {
        "purpose": "Analytics placeholder (Phase 2).",
        "contains": "Analytics.tsx.",
        "responsibilities": "Shell for future insights dashboard.",
        "future": "Full analytics module.",
    },
    "frontend/src/components": {
        "purpose": "Reusable UI components.",
        "contains": "common, forms, maps, charts, marketplace, dashboard.",
        "responsibilities": "Design system building blocks.",
        "future": "Storybook, accessibility audit.",
    },
    "frontend/src/components/common": {
        "purpose": "Generic UI primitives.",
        "contains": "Button, Card, Modal placeholders.",
        "responsibilities": "Consistent styling wrappers.",
        "future": "shadcn/ui or custom design system.",
    },
    "frontend/src/components/forms": {
        "purpose": "Form controls and validators.",
        "contains": "Input, Select placeholders.",
        "responsibilities": "Listing and auth forms.",
        "future": "react-hook-form integration.",
    },
    "frontend/src/components/maps": {
        "purpose": "Leaflet wrappers.",
        "contains": "MapContainer placeholder.",
        "responsibilities": "Map initialization and layers.",
        "future": "GeoJSON layer components.",
    },
    "frontend/src/components/charts": {
        "purpose": "Chart placeholders for mandi/analytics.",
        "contains": "Chart placeholder component.",
        "responsibilities": "Price history visualization shell.",
        "future": "recharts or chart.js.",
    },
    "frontend/src/components/marketplace": {
        "purpose": "Marketplace-specific UI.",
        "contains": "ListingCard placeholder.",
        "responsibilities": "Listing grid and filters UI.",
        "future": "Infinite scroll, compare.",
    },
    "frontend/src/components/dashboard": {
        "purpose": "Dashboard widgets.",
        "contains": "StatCard placeholder.",
        "responsibilities": "KPI cards for farmers.",
        "future": "Customizable dashboards.",
    },
    "frontend/src/hooks": {
        "purpose": "Custom React hooks.",
        "contains": "useAuth, useMap, useMandi.",
        "responsibilities": "Encapsulate API and state logic.",
        "future": "useNotifications, useWebSocket.",
    },
    "frontend/src/services": {
        "purpose": "HTTP API client layer.",
        "contains": "api.ts, authService, cropService, mandiService, mapService, messageService.",
        "responsibilities": "Axios calls to backend.",
        "future": "Generated clients from OpenAPI.",
    },
    "frontend/src/context": {
        "purpose": "React context providers.",
        "contains": "AuthContext, UserContext.",
        "responsibilities": "Global auth and user state.",
        "future": "Theme, locale providers.",
    },
    "frontend/src/layouts": {
        "purpose": "Page layout shells.",
        "contains": "DashboardLayout, AuthLayout.",
        "responsibilities": "Nav, sidebar, auth chrome.",
        "future": "Responsive mobile nav.",
    },
    "frontend/src/routes": {
        "purpose": "Routing configuration.",
        "contains": "AppRoutes, ProtectedRoutes.",
        "responsibilities": "Route tree and guards.",
        "future": "Role-based route maps.",
    },
    "frontend/src/types": {
        "purpose": "TypeScript domain types.",
        "contains": "user, crop, mandi types.",
        "responsibilities": "Shared interfaces with API.",
        "future": "Codegen from OpenAPI.",
    },
    "frontend/src/utils": {
        "purpose": "Frontend utilities.",
        "contains": "constants.ts, helpers.ts.",
        "responsibilities": "Formatting, env constants.",
        "future": "Date/i18n helpers.",
    },
}

AI_MODULES = [
    ("backend/app/ai_modules/crop_recommendation", "Crop Recommendation", "Soil/weather-based crop suggestions."),
    ("backend/app/ai_modules/yield_prediction", "Yield Prediction", "Expected output forecasting."),
    ("backend/app/ai_modules/price_forecasting", "Price Forecasting", "Mandi price prediction."),
    ("backend/app/ai_modules/disease_detection", "Disease Detection", "Image-based disease classification."),
    ("backend/app/ai_modules/weather_intelligence", "Weather Intelligence", "Localized weather insights."),
    ("backend/app/ai_modules/irrigation_engine", "Smart Irrigation", "Irrigation recommendations."),
    ("backend/app/ai_modules/ai_assistant", "AI Assistant", "Multilingual farmer assistant."),
]

ML_MODULES = [
    ("ml-services/crop-recommendation", "Crop Recommendation Service"),
    ("ml-services/yield-prediction", "Yield Prediction Service"),
    ("ml-services/price-forecasting", "Price Forecasting Service"),
    ("ml-services/disease-detection", "Disease Detection Service"),
    ("ml-services/weather-intelligence", "Weather Intelligence Service"),
    ("ml-services/irrigation-engine", "Irrigation Engine Service"),
    ("ml-services/ai-assistant", "AI Assistant Service"),
    ("ml-services/shared", "Shared ML utilities"),
]


def write_readme(folder: Path, meta: dict[str, str]) -> None:
    name = folder.name.replace("_", " ").replace("-", " ").title()
    content = f"""# {name}

## Purpose
{meta["purpose"]}

## Contains
{meta["contains"]}

## Responsibilities
{meta["responsibilities"]}

## Future Expansion
{meta["future"]}
"""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "README.md").write_text(content, encoding="utf-8")


def main() -> None:
    for rel, meta in FOLDERS.items():
        write_readme(ROOT / rel, meta)

    for rel, title, desc in AI_MODULES:
        write_readme(
            ROOT / rel,
            {
                "purpose": f"Phase 2 placeholder adapter for {title}.",
                "contains": "__init__.py, client.py placeholders.",
                "responsibilities": f"{desc} (not implemented).",
                "future": f"Call ml-services/{rel.split('/')[-1]} over HTTP.",
            },
        )

    for rel, title in ML_MODULES:
        write_readme(
            ROOT / rel,
            {
                "purpose": f"Standalone microservice placeholder for {title}.",
                "contains": "README.md, architecture.md, placeholder.py.",
                "responsibilities": "Future model training and inference.",
                "future": "Deploy on Kubernetes with GPU nodes where needed.",
            },
        )

    print(f"Wrote {len(FOLDERS) + len(AI_MODULES) + len(ML_MODULES)} README files.")


if __name__ == "__main__":
    main()
