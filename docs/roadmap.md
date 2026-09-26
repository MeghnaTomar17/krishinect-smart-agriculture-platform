# KrishiNect Engineering Roadmap

## Phase 1 – MVP Foundation (Current)

**Goal**: Stable platform for farmers and buyers.

| Area | Deliverables | Status |
|------|--------------|--------|
| Scaffold | Folder structure, docs, placeholders | ✅ Complete |
| Auth | JWT, farmer/buyer registration, RBAC | ✅ Complete (M1) |
| Farmer dashboard | Profile, listings, basic stats | ✅ Complete (M1–M2) |
| Buyer dashboard | Browse, search, filter, contact | ✅ Complete (M2–M3) |
| Marketplace | CRUD listings, categories, pricing | ✅ Complete (M2) |
| Mandi | API layer, state/crop filter, history-ready schema | ✅ Complete (M2) |
| GIS | PostGIS + Leaflet, farm storage | ✅ Complete (M3) |
| Messaging | Internal buyer ↔ farmer messages | ✅ Complete (M3) |
| Deployment | Docker Compose, env templates | 🔲 Partial (M4) |
| Tests | API integration tests | 🔲 Partial (M4 – auth, crops, mandi, maps, messages) |

## Phase 2 – AI & Intelligence (Placeholders Only)

Implement only after Phase 1 is production-stable.

1. Crop Recommendation Engine  
2. Yield Prediction  
3. Mandi Price Forecasting  
4. Disease Detection (vision)  
5. AI Agricultural Assistant (multilingual)  
6. Weather Intelligence  
7. Smart Irrigation  
8. Analytics Dashboard  

Each module: `ml-services` + `backend/app/ai_modules` adapter + frontend surface.

## Phase 3 – Ecosystem Expansion (Future)

- Agricultural experts, government, cooperatives roles
- Payments and escrow
- Mobile apps (React Native or Flutter)
- Offline-first field data collection
- National mandi data pipelines

## Phase 4 – Enterprise & Cloud Scale (Future)

- Multi-tenant agribusiness orgs
- Advanced observability and SLOs
- Federated learning (research track)
- AWS multi-region deployment

## Milestone Suggestions

| Milestone | Target |
|-----------|--------|
| M1 – Auth & profiles | End of sprint 1 |
| M2 – Marketplace + mandi read API | Sprint 2 |
| M3 – GIS + messaging | Sprint 3 |
| M4 – Hardening & deploy | Sprint 4 |
| M5 – First AI pilot (one module) | Phase 2 kickoff |

## Success Metrics (Phase 1)

- Farmers can register, list crops, view mandi prices
- Buyers can search listings and message farmers
- All services run via `docker compose up`
- Test suite passes in CI
