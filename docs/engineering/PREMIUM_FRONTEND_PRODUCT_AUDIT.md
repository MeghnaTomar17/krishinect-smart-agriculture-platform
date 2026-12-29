# KrishiNect — Premium frontend engineering audit & implementation checkpoint

**Scope:** Existing React 18/Vite/TypeScript frontend in the KrishiNect repository. Source-level product audit and incremental implementation, not a release certification. Existing working-tree modifications were present before this task; they have not been reverted, staged, or committed. No backend contracts, training code, model artifacts, datasets, or separate M06 V2 package were changed by this task.

## 1. Product & route audit

Classification describes the initial source-level state. "Functional" means a real workflow is wired to the existing service; it does not mean a live endpoint or browser layout was reverified. "Production-quality candidate" is reserved for already coherent workflows with tests and explicit states; no screen is certified for production without live browser acceptance. Qualification restrictions in M04–M06 are honest product limitations, not missing frontend controls.

| Route / screen | Initial classification | Findings and current treatment |
| --- | --- | --- |
| / | Functional | Session-aware redirect to the correct role home. Preserved. |
| /login | Production-quality candidate | Existing split auth layout, FormField labels, submit and error states. Shared token and contrast refinements; preserved session flow. |
| /register | Production-quality candidate | Farmer/buyer registration and required fields. Shared responsive/form treatments; no changes to auth payloads. |
| /forgot-password | Functional, visually unfinished | Existing reset request and feedback. Shared forms and alert treatment. |
| /reset-password | Functional, visually unfinished | Existing token-driven reset and feedback. Preserved. |
| /check-email | Functional, visually unfinished | Existing verification instructions and resend flow. Preserved. |
| /verify-email | Functional | Existing verification result and navigation. Preserved. |
| /farmer | Functional, visually unfinished | Eight initially equal KPI cards, trade-led hero, no weather preview or dedicated disease observations. Now field-led hero, lower-emphasis commerce metrics, farm records, field-linked weather, prediction and disease records, market prices with units, module links, activity. Existing counts and retry behavior preserved. |
| /buyer | Functional, visually unfinished | Existing actual listings, messages, inquiries and market records. Shared dashboard treatment and explicit price units. |
| /farms | Functional, visually unfinished | Farm/field grouping, archived view, create and assign workflows. Shared panels/buttons/state styles; retain association and ownership logic. |
| /fields/:fieldId | Functional, visually unfinished | Field details, crop cycles, soil readings, timeline, archived state, field-linked predictions. Shared surfaces and readable forms. Preserve revision and prediction provenance. |
| /maps | Functional, visually unfinished | Leaflet, existing WGS84 point/polygon editing, drag/undo/removal, GeoJSON import/export, area calculation by backend, records. Upgrade to a map-first workspace with contextual toolbar, legend/layer controls under map, more visual space, keyboard entry of point coordinates, and explicit archive confirmation dialog. |
| /crop-recommendation | Functional, visually unfinished | Actual M01 inputs and result cards, top predictions, field history. Preserve actual scores and limits; unify layout/control/result styling. |
| /fertilizer-recommendation | Functional, visually unfinished | Actual M02 fields, result/conditions/history. Preserve scope and model-returned scores; shared treatment. |
| /disease-detection | Functional, visually unfinished | Image validation and preview, classification + uncalibrated scores, optional Grad-CAM, knowledge search, field linkage, location privacy and observation map. Result surface, upload control, live-region treatment and consistent forms. No diagnostic claim. |
| /yield-prediction | Functional, restricted capability | Qualified historical combinations only (2017–2022), no individual-field forecast. Actual options, estimate, qualification and saved history. Styled result panel without expanding capability. |
| /irrigation-intelligence | Functional, restricted capability | Measured input confirmation, persistence estimate, qualified monitored site only, not irrigation prescription. Shared input and result surfaces; no fabricated readings or recommendations. |
| /price-forecasting | Functional, restricted capability | Historical research-only history, qualification status and exact series/horizon support. Existing route lacked farmer sidebar entry. Now first-class navigation, readable chart with axes, observed range and accessible data table, supported horizon feedback. Unqualified result generation remains disabled. |
| /weather | Functional, visually unfinished | Existing field selector, seven-day forecast, stale marker and threshold advisories. Fix prior-field response race, avoid premature empty messaging, add field-map empty-state action, improve layout and contrast. |
| /mandi | Functional, visually unfinished | Existing filters, dated records, data provenance, market snapshots, trend, nearby lookup. Add real observed-price chart (no interpolation across gaps), scrollable table, explicit load/empty/error states and retry, protect filter request order, clarify state-level snapshot vs detailed filters. Nearby results remain tied to submitted search criteria. |
| /marketplace | Functional, visually unfinished | Public/authenticated browse, filtering, optional distance-based search, favorites and listing actions. Shared responsive controls/cards, no fabricated images or listings. |
| /marketplace/:id | Functional, visually unfinished | Existing listing detail, owner/buyer actions, location and contacts subject to backend policy. Shared styling; preserve authorization. |
| /marketplace/mine | Functional, visually unfinished | Farmer's listings and pagination/status actions. Shared cards/buttons; no change to listing service. |
| /marketplace/create | Functional, visually unfinished | Existing validation, image preview and location consent. Shared input and buttons. |
| /marketplace/:id/edit | Functional, visually unfinished | Shares listing form, revision/ownership behavior preserved. |
| /inquiries | Functional, visually unfinished | Role-specific inquiry actions and statuses. Shared form/panel and badges. |
| /messages | Functional, visually unfinished | Threads, conversation, older messages, composer, unread counts. Correct legacy button rules that painted thread rows as generic filled buttons. |
| /notifications | Functional with false-empty edge case | Existing read actions, pagination and related-message links. Failed loads no longer claim an empty inbox; shared states. |
| /analytics | Functional, visually unfinished | Date-filtered farmer activity and buyer inquiries; market observations. Guard request generation, give M03–M05 human-readable names, avoid buyer-style empty analytics for admins (role guard). |
| /knowledge | Functional, corpus dependent | Search approved-document passages and provenance, abstain when insufficient. Shared panels/forms; not generalized AI chat. |
| /profile | Functional for farmer/buyer; broken role edge for admin | Previously admin followed buyer-profile request path. Admin now receives account-security settings only; no invented admin profile API. Save feedback and inaccessible/unloaded profile guard. |
| /admin | Functional, visually unfinished | Existing moderation, user/listing status, source management. Shared surfaces; retain explicit operations and API authorization. |
| Unknown route | Missing | Added intentional not-found recovery with sign-in or role-specific home link. |

### Shared component/interaction inventory

- **Layouts:** AuthLayout, DashboardLayout. Keep the branded existing auth story. Group role-specific navigation into workspace, field intelligence, markets/trade and account/resources. Current route is reflected in the header; separate module icons; scrollable sidebar; open/close/Escape and keyboard focus loop for mobile drawer.
- **Primitives:** Button, Card, FormField, States (Loading, ErrorNotice, EmptyState, Pager), StatCard. Reuse existing primitives and provide consistent visual tokens; new ConfirmDialog for the map archive workflow. The rest of the native-confirmation call sites are unchanged.
- **Fields:** FieldContextSelect/SavedNotice, FieldRecords, PredictionList, IntelligenceHistory. Existing linkage, source/version, limitation, null-confidence and save states retained. Dashboard fetches M03 separately so recent disease history is not dependent on the mixed-prediction page.
- **Maps:** MapContainer, FarmMap, useMap/mapService. Existing map layers, marker assets, polygon fitting, observation viewport, drag handles, GeoJSON workflows and server-side geometry validation retained. Point creation is now keyboard-operable via explicit coordinate entry. No extra tile provider or fake basemap.
- **Charts:** Replaced the unused PriceChart primitive shell with a reusable real-data chart. Works for both observed daily mandi records and weekly research history, handles a single observation, never connects across missing intervals, includes unit and tick labels. Existing analytics activity chart remains in place.
- **Marketplace and mandi:** ListingCard, BuyerActions, LocationFields, NearbyMarkets, SourceStatus. Existing privacy/location consent and real API behavior retained. Nearby discovery now avoids displaying old results as if they match edited criteria.
- **Auth and route boundaries:** AuthContext, ProtectedRoute, public marketplace layout, lazy route loading, logout, role navigation, unread counters. Existing auth contract preserved. No new auth mechanism.
- **Supporting components:** Profile/AccountSecurity, Chat, Notifications, Admin, Knowledge and Analytics share the new visual foundation; no wholesale rewrites.

Most important initial cross-screen inconsistencies: mixed legacy and UI button cascade (including negative/quiet/thread variants), disconnected page header styles, different panel radii/shadow treatments, overly prominent KPI hierarchy, repeated decorative eyebrows, missing M06 navigation, missing intentional 404, narrow map emphasis, and stale-data/false-empty edge cases. Console output initially appeared to corrupt some Unicode icons, but UTF-8 source inspection confirmed the actual characters were valid; no encoding repair was needed.

## 2. Design system

Implementation: `frontend/src/product.css` loaded after `index.css`. The existing stylesheet has accumulated several layers; the new file is a deliberately isolated migration layer, not a finished deletion of all legacy selectors.

| Foundation | Treatment |
| --- | --- |
| Forest | #17352b sidebar/deep surfaces, #214b3b headings, #286247 actionable |
| Leaf | #e8f1e9 state tint, #d8e6a7 restrained active accent |
| Canvas / surface | #f4f6f2 / #ffffff |
| Text / muted | #21352c / #53665a |
| Border | #dce4dc |
| Semantic colors | Red #a22b25, amber #80530e, blue #315d81; keep explicit text labels |
| Typography | System stack (existing Inter/Aptos/Segoe UI fallback), restrained 1.75–2.4 rem page title, 1.15 rem section title, .9375 rem body, .78 rem caption |
| Spacing / radii | 4px-based spacing tokens; 12px cards; 8px controls |
| Elevation | Fine borders + restrained 2px shadow; no new ornamental gradients |
| Buttons and forms | Solid primary, quiet/secondary, destructive variants, minimum 40px common control height, visible focus, input max-width, file-picker feedback, checkboxes in line with labels |
| State surfaces | Error/success/warning, loading spinner alongside status, distinct empty and failed states, disabled options with qualification explanation |
| Navigation | Grouped role-aware navigation, active route, distinct module icons |
| Data display | Tabular numerals, compact metrics, clearly dated data, chart gaps and units, keyboard-focusable horizontally scrollable table regions |
| Responsive | 1100/800/560px product breakpoints; collapse map/forms and dashboard at narrow sizes, preserve local table overflow, flexible actions; reduced-motion behavior inherited and extended |

### Architecture decisions

- Preserve existing page components and services instead of replacing working flows.
- No dependency changes. Native HTML dialog, CSS and existing Leaflet/React Router are sufficient for this increment.
- Dashboard uses actual first available field from the existing field list for the weather preview, with a labeled field name and link to its weather route. This is not location inference or a user-configured default field.
- Explicitly separate research snapshots from current-market data; new chart visualizes only actual returned observations.
- Shared styles intentionally improve low-priority screens without asserting they received individually reviewed redesigns.
- No external image assets introduced: the existing auth/brand treatment remains; data-first pages prioritize working workflows.

## 3. Verification and acceptance matrix

See final test evidence below. Browser verification attempted with a Vite server bound to 127.0.0.1:5178. Vite reported ready; both a local HTTP probe and the in-app browser timed out. A headless screenshot attempt produced no file. The temporary development server was stopped. No screenshot has been invented or saved as evidence. Browser screenshots, visual regression, real map tiles and live API acceptance remain open.

| Verification | Evidence / scope |
| --- | --- |
| Baseline tests | 23 files, 84 tests passed |
| Navigation | Unit tests for farmer-only M06 visibility, active route, buyer exclusion, drawer Escape and unknown-route recovery |
| GIS | Existing polygon coordinate, editing revision, marker viewport and map tests; added point coordinate entry and archive confirmation regression |
| Dashboard | Existing accurate metrics and partial failure recovery tests; field-specific weather preview and stale labeling test |
| Weather | Existing actual provider attribution and unavailable tests, new stale response test |
| Price | M06 exact support and unavailable/snapshot tests, real observations chart gap and single-point tests; mandi stale filters and retry/failure vs empty tests |
| Account and activity | Admin account role behavior and failed-notification false-empty test |
| Accessibility | Existing axe checks for representative empty states and labeled forms. Color contrast disabled in jsdom; not equivalent to full WCAG testing. Focus styles, drawer keyboard handling, labels, native dialog and keyboard scroll regions source-reviewed. |
| Responsive | Source-level breakpoints, minmax tracks, wrapping, max-width and localized scroll reviewed. No browser viewport evidence yet. |
| Live backend and E2E | Not executed: browser preview could not connect and no live acceptance environment was established. Existing integration contracts remain untouched. |

## 4. Remaining backend/service dependencies (no changes made)

- M06 V2 data/model qualification and published service readiness; history can remain available with forecast unavailable. No production future-price claim.
- M04 only qualified historical regional data; M05 persistence only for its monitored scope. No farm-specific yield or irrigation scheduling capability inferred.
- M03 readiness and approved knowledge corpus; no fabricated explanations, treatment instructions or calibrated confidence.
- Weather service/provider and real owned saved field; cache freshness and attribution remain explicit.
- Approved mandi import and sourced market coordinates; source/variety/unit/date provenance, straight-line distance rather than road travel distance.
- Real marketplace listings and user-defined location permission; no fake trading/order/payment workflow. Analytics cannot claim completed-order totals without backend capability.
- Live database/session/authentication and protected role/service validation; external map tile connectivity.
- Existing server-provided geometry areas and field revision validation; no fabricated client area approximation.
- Admin account profile API is not assumed; only existing account-security workflow is offered.

## 5. Remaining frontend work and release gate

The next required step is a genuine browser acceptance pass, not further speculative UI styling. Start the local stack with the existing guarded browser script in an authorized environment. Use verified farmer, buyer and admin test accounts and real/disposable test rows. Capture screenshots (desktop 1440px, tablet 768/1024px, mobile 360/390px); before captures must use the exact original revision/working-tree snapshot, not an approximation from Git HEAD. Check scroll widths and fit at each viewport.

1. Verify every route, anonymous marketplace, session expiry, unauthorized role redirection, notification/inquiry/chat actions, page reload and browser navigation.
2. Verify map tile visibility, zoom/pan, point and polygon creation, edit/drag/undo, area returned on save, import/export, archive/restore, field records and geotagged disease map; use genuine disposable fields.
3. Verify actual model/service responses, qualification states, field linkage, save and history; test the same page with service errors and empty data.
4. Verify current/stale weather, actual mandi source and chart gaps, location-denied and no-nearby-result paths.
5. Inspect visual layout/screenshots, keyboard-only flow, screen reader announcements, contrast including disabled/muted/button states, focus return, modal trapping, tables and browser zoom. Use axe with real rendered browsers, not only jsdom.
6. Migrate remaining native confirmation prompts to the shared dialog incrementally with destructive-action regressions; rationalize legacy CSS into the tokens once visual parity is established.
7. Consider a stronger farm/map selection workflow (a deliberate explicit inspect-versus-draw mode, fit selected polygon bounds, map-provider failure feedback), and separately review all lower-priority screen composition. Confirm that field lists and results remain honest on API failures.
8. Add browser E2E suite/visual-regression artifacts and more unit coverage for CRUD/account/analytics/marketplace behavior. Do not declare the frontend release-ready until these gates pass.


### Token contrast calculation (not full-page evidence)

Computed WCAG relative-luminance contrast from the chosen token values: ink on white 13.04:1; muted on white 6.15:1; muted on canvas 5.65:1; white on primary 7.17:1; white on danger 7.22:1; lime on forest 9.99:1; sidebar group label on forest 7.24:1. All seven combinations exceed 4.5:1 for normal text. Actual CSS cascade, focus indicators, icon-only controls, disabled controls and all legacy color combinations still need browser-based review.

### Final automated verification — 2026-12-28

| Command | Result |
| --- | --- |
| Baseline `npm.cmd test -- --reporter=dot` | 23 files, 84 passed |
| Final `npm.cmd run lint` | Passed, zero ESLint warnings/errors (`--max-warnings 0`) |
| Final `npm.cmd run build` | Passed, TypeScript project build + Vite production bundle, 204 modules transformed |
| Final `npm.cmd test -- --reporter=dot --maxWorkers=4` | **27 test files, 98 passed, zero failed** (41.27 seconds) |
| `git diff --check -- frontend` | Passed; Git emitted a line-ending normalization notice only |

Fourteen new test cases were added over the baseline. An earlier high-concurrency run encountered one dashboard assertion timeout while its asynchronous initial render was still loading; that dashboard test file passed alone, and the final complete run with four workers passed. Existing React Router future-flag warnings and jsdom's canvas limitation appeared; they do not represent passing browser color-contrast verification. No tests were omitted from the final run.

**Overall gate:** implementation and automated regression **PASS**; live browser, responsive screenshot, browser accessibility/color-contrast and API E2E acceptance **PENDING**. No commit, staging, push or deployment performed.
