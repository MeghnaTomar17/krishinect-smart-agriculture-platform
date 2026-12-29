# Living Terrain — Phase 0 audit and Phase 1 transformation proposal

**28 December 2026 IST — owner approval required.** This is a source-level audit and visual-design proposal, not a production change. Existing independent work and uncommitted changes are preserved. No Git writes, backend/ML/db changes, service startup or broad regression tests.

## Phase 0 — current real implementation

- Stack: React 18.2, TypeScript, Vite 6.4.6, React Router 6, Axios, Leaflet 1.9.4/react-leaflet. Vitest, Testing Library, jsx-a11y ESLint and axe-core already installed. No need for a framework migration, animation library, external chart library or Tailwind.
- Routes: AppRoutes.tsx declares 33 path entries including wildcard. Root currently redirects to login or role home; no independent public landing page. Anonymous marketplace and details have a separate minimal public header; authenticated marketplace uses DashboardLayout. Login/register/recovery/check-email/verify-email are under AuthLayout. Farmer, buyer, admin protected; shared mandi/knowledge/messages/notifications/profile and role-specific analytics. Lazy feature routes, Suspense and ProtectedRoute are present. Proposed landing route must retain authenticated root redirect and every existing deep link; no change to authorization.
- DashboardLayout.tsx: current fixed dark grouped sidebar, white topbar and account footer; icon paths inline, groups differ by role. Existing mobile drawer has focus trap, Escape, focus return, independent scroll and body overflow restoration. Unread indicators and logout already wired. Avoid losing these when compacting navigation.
- Styling: index.css (58,292 bytes) is legacy global rules, product.css (16,145 bytes) is loaded afterward by main.tsx. Existing tokens already cover green/canvas/semantic colors and shared controls; legacy global input/button/panel CSS still cascades. White surfaces, repetitive rounded panels and standardized grid/page header typography create the familiar admin-template composition. AuthLayout is already split-screen with CSS landscape shapes and a small mark, not real photography. No usable local photography or fonts observed in public/ or src/assets/; placeholders/readmes only.
- FarmerDashboard.tsx: current hero, four metric cards and sections, Promise.allSettled for independent data sources; fields, area/cycles, inquiries, saved predictions, weather, prices, threads and notices. Preserve unavailable section distinction and refresh; field map can become primary only when owned geometry exists. No fabricated map, metrics or cross-location weather.
- GIS: FarmMap.tsx and MapContainer.tsx already implement point/polygon display, selection, drawing/vertex movement, filtering, explicit marker assets, viewport and revision-aware server workflow. Keep Leaflet, map/provider attribution, coordinate order, field ownership and actual server area. Main design issue is composition and constrained height; no new satellite data.
- Intelligence: M01/M02 existing forms and model scores; M03 upload, attention image, field/geotag/save/history; M04 historical regional year selection; M05 measured persistence contract; M06 currently titled Mandi price forecasting with a prominent qualification panel and always-visible horizon form. M06 copy currently says source/final qualification not completed; actual outcome is completed evaluation, no passing horizons. Post-approval frontend-only wording must reflect outcome, and historical price chart becomes primary. Preserve role/availability gates and API.
- Commerce: CropListings.tsx uses actual category/query/location/unit/price/quantity/sort/pagination; ListingCard uses source image or category fallback and role/status-sensitive actions. Do not use illustrative category photography as actual listing inventory. Marketplace creation/edit/archival/favorite/inquiries/messages remain existing flows. Knowledge.tsx searches approved sources; no content invention. Admin has dedicated data/knowledge management; audit and status operations unchanged.
- Existing responsiveness uses 1040/800/560 and other page-local breakpoints, reduced-motion rules, accessible focus and semantic state primitives. Source audit does not prove actual layout or contrast in browser at all widths. No fresh screenshots of live data or responsive inspection performed because consolidated runtime acceptance is deferred. Earlier PREMIUM_FRONTEND_PRODUCT_AUDIT.md records prior 98 automated tests/build/lint passing as historical evidence, not a result of this proposal.

## Phase 1 — visual proposal

See LIVING_TERRAIN_DESIGN_SYSTEM.md for tokens, typography, navigation and component inventory. Concept boards paired by public/overview, geospatial/diagnostics, market research/commerce. All depicted fields, plant images, sample chart marks and listings are illustrative only, not captured app state. Use them to approve visual direction, not verify functionality.

| Surface | Composition after approval | Preservation guard |
|---|---|---|
| Public landing | Cinematic aerial hero, editorial capability sections, two CTAs, farmer/buyer journeys, footer | New public UI only; retain existing root contract for authenticated user, sign in/register/marketplace routes |
| Auth suite | Shared editorial split, local approved photo, form-centered mobile | No validation, token, cookie, verification or recovery changes |
| Farmer home | Asymmetric map-first owned-field context, compact land/activity strip and contextual shortcuts | Empty onboarding when no field; no false weather or area |
| M01 | Structured measurement inputs, botanical result presentation | Score not calibrated probability; no unsupported agronomy |
| M02 | N/P/K input groups and distinct nutrition workspace | No invented dosage or nutrient targets |
| M03 | Two-panel diagnostic lab, preview, attention overlay and saved observations | Same upload, concurrency, history, coordinates, privacy and Grad-CAM caveat |
| M04 | Regional historical analytics studio with large unit-labelled estimate | Only supported crop/district/year; no invented comparisons or live farm claim |
| M05 | Soil-moisture measurement console, restrained water accent | Persistence only, no irrigation schedule or water amount |
| M06 | Chart-first Market Price Intelligence, exact series/commodity selection and provenance; concise forecast research notice | 0/3 qualified horizons; no active forecast claims, no false live rates; retain conditional qualified flow |
| GIS / farms / field | Full map canvas, mode toolbar, field context inspector, list/record views | Preserve valid coordinates, revisions, ownership, archive/edit, OSM attribution, field filtering |
| Weather | Environmental timeline, field context and freshness | Actual provider values, unavailable/stale state and no cross-location fallback |
| Operational mandi | Search and compare real observations with source, units and dated freshness | Verified coordinates only, actual import audit, separate from M06 |
| Marketplace / seller | Editorial catalogue, real imagery or clear missing placeholder, compact filters; selling forms/status | Existing units, pagination, public visibility, role checks, state transitions |
| Buyer home / saved / inquiries | Commerce-oriented home, saved and messaging paths | No invented orders, reservations, sellers or transaction features |
| Knowledge | Search-led editorial resource library, readable source passages | Approved corpus only; no fabricated citations or recommendations |
| Admin / account / messages / notifications / analytics | Restrained operational layouts, clear statuses and density | Existing moderation, audit, messages, session lifecycle, analytics units |

## Navigation and migration sequence

Farmer category rail: Overview (farmer home); Land (farms/fields, map, weather); Intelligence (all M01–M05); Markets (operational mandi, M06 research, marketplace, my listings, inquiries, analytics); Resources (knowledge, messages, notifications, profile). Buyer: Overview, Discover (marketplace, mandi), Trade (inquiries/messages), Insights (analytics), Resources/account. Admin: Operations (admin, market data/knowledge management existing views), Marketplace, Mandi, Resources/account. Keep every permitted route and visible account actions. Implement links via existing React Router and preserve route guards and lazy imports. No backend schema/API work.

Phase 2 tokens and shared shell/primitives (4–6 hours); Phase 3 landing/auth (4–5); Phase 4 field/dashboard/ML/GIS/weather/mandi (8–12); Phase 5 commerce/knowledge/admin/messaging (5–7); Phase 6 responsive/a11y/polish (4–6); Phase 7 consolidated tests/browser acceptance (3–5 plus external blockers). Estimated 28–41 focused hours, dependent on owner asset review and live app/fixtures. Prioritize high-impact landing, shell, map and lab/market workspace; defer secondary decorative motion, custom chart toolkit, new maps or speculative features. No ETA guarantee.

## Regression risk and acceptance gates

Risk: route/role/session regression from navigation changes; map drag/resize/fit and popup; upload async lifecycle; conditional M06 publishing state; unit-safe filtering and source/identity differences; responsive dialogs/tables/drawer; API error/stale/empty semantics; CSS cascade; asset size. Perform focused checks during migration, then one full consolidated TypeScript, ESLint, Vitest and production build + authorized browser role/workflow, screenshot, responsive, axe and manual keyboard checks. See FRONTEND_VISUAL_ACCEPTANCE_REPORT.md. Do not stage assets or deploy until reviewed.

**STOP:** Phase 0/1 only. Await explicit approval of design concept before altering frontend.


## Concept review notes (generated design boards)

Three paired visual boards have been generated in the conversation: landing/farmer home; GIS/plant laboratory; historical market intelligence/marketplace. These are static design renders, not screenshots or functional prototypes. The strongest transferable ideas are terraced-farmland photography, contour/furrow mark, editorial display type, warm ivory canvas, map-dominant workspace and chart-first market research.

Important corrections before implementation: the illustrative aerial imagery in GIS/home is not a licensed live basemap; retain actual existing OSM tile provider and attribution. The GIS mockup's delete, place search and other illustrative controls are not approved new capabilities; preserve actual archive/draw/edit only. M03 render mentions HEIC and sample file limits/analysis guidance that are not a contract; use existing accepted formats, validation and model-produced output only. M06 sample chart uses a Haryana market/date not verified by the actual 50-series history; actual API-supported Maharashtra series, cutoff, unit and gap-aware chart must replace all sample labels/curves. Buyer mockup top navigation and saved searches/alerts sample may show unimplemented or unauthorized destinations; use role-specific existing routes only. No illustrative listing images, invented seller records, numeric measures, field locations or real-world claims are to be shipped. Wordmark/rail variation between boards is conceptual; select one consistent mark and rail on approval.

The generated images were delivered inline in this conversation and not installed into the repository, and are not production-approved assets. The concept board is not a substitute for the later before/after screenshots or browser acceptance.
