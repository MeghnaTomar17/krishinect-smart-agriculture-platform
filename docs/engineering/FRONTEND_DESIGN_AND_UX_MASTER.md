# KrishiNect Frontend Design and UX Master

**Status:** planned backlog and design brief, 27 December 2026 IST. R01 functional acceptance is owner-confirmed; this is not a completed redesign or accessibility certification. No UI implementation in the R01 closure.

**Authority:** [master product document](../../KrishiNect_Product_Development_Master_FINAL.md), particularly sections 3, 16, 19 and the R00-R10 execution overlay; retain the complete F01-F27 product scope and priorities. [Execution plan](EXECUTION_PLAN.md) owns dependencies and acceptance. This document specifies experience and design requirements, not new API contracts or an expanded release commitment. Preserve the existing React/TypeScript application, FastAPI contracts, roles and all six independent ML models.

## 1. Observed UX issues

| ID | Owner observation | Likely inspection surface (not a proven root cause) | Target / acceptance criteria | Status |
|---|---|---|---|---|
| UI-01 | Crop prediction heading has poor text contrast. | /crop-recommendation; frontend/src/pages/recommendation/CropRecommendation.tsx; shared styles in frontend/src/index.css | Measure rendered heading foreground/background in the result state, including gradient surfaces if present; meet applicable WCAG AA contrast, retain semantic heading and legibility at all supported sizes. No change to result data. | Open; measurement and fix deferred. |
| UI-02 | Fertilizer prediction heading has poor text contrast. | /fertilizer-recommendation; frontend/src/pages/recommendation/FertilizerRecommendation.tsx; shared result styles | Same accessible result heading and contrast test as UI-01; preserve label (including NPK punctuation), confidence and model version. | Open; measurement and fix deferred. |
| UI-03 | Farmer sidebar does not scroll independently. | frontend/src/layouts/DashboardLayout.tsx; sidebar and main-content styles in frontend/src/index.css | On short desktop/tablet viewports, sidebar navigation scrolls independently without moving the main workspace; all menu items, account and logout controls keyboard reachable; mobile drawer and body scrolling remain correct. | Open; reproduction and fix deferred. |

These are owner-reported findings, not measured contrast ratios, inspected screenshots, or verified CSS causes. Triage severity against actual reachability/readability before implementation. They are not reported functional blockers in B01-B09; resolve before the release UX gate and escalate any discovered inaccessible core workflow promptly. Treat UI-01/02 as a shared result-component issue if evidence supports it. Keep changes small and separate from application schema/auth changes.

## 2. Target experience

Create an original, premium startup-grade agricultural workspace: calm, confident and practical rather than a template-like dashboard. Prioritize legibility outdoors, users on inexpensive phones and intermittent connectivity, and real tasks (manage a field, make an informed decision, sell or buy produce, communicate). The brand should be coherent across public and authenticated surfaces. Use meaningful agricultural imagery only when useful; choose properly licensed assets and appropriate alt text. No copied proprietary interfaces, ornamental filler, made-up KPIs, or decorative claims.

- **Farmer:** field-first navigation; dashboard summaries driven by real records, contextual next action, recent observations and recommendations. Access all authorized field-linked intelligence from Field Detail without repeatedly entering field identity.
- **Buyer:** marketplace-first discovery, understandable offer/inquiry status, contextual messages and notifications; never display private farm coordinates, unauthorized history or farmer-only prediction actions.
- **Visitor/account:** straightforward entry points, sign-in, registration, verification and reset; protected deep links return safely. Do not expose admin or unfinished capability links as if ready.
- **Admin/knowledge:** retain the master document's conditional/target scope, secure minimum and owner approval gates; design a restrained moderation/operational workspace and cited retrieval screens only when the backing capability exists.

## 3. Global design system (proposed, validate in design review)

| Layer | Direction and constraints |
|---|---|
| Color | Earthy leaf/forest greens as primary brand accents, warm neutral background and high-contrast dark text; distinct accessible info/success/warning/error tokens. Define semantic text, surface, border, focus and interactive states; measure actual contrast, including charts and result heroes. Never encode status only in color. |
| Typography | Readable, system-compatible sans-serif, clear display/title/body/label hierarchy, tabular figures for prices/measurements, scalable text and restrained weight. Keep headings readable over colored surfaces. |
| Spacing and layout | Consistent 4/8px-based spacing, predictable content widths, visual hierarchy, restrained radius/elevation; allow dense data tables without cramping. Set token values during visual review rather than inventing a new component dependency. |
| Components | Clear primary/secondary/destructive buttons; inputs, selects, unit suffixes, text areas, upload dropzone, badges, tabs, tables, cards, alerts, skeletons, drawers/modals, tooltips and accessible charts. Reuse existing components and refactor shared patterns incrementally. |
| App shell | Desktop persistent sidebar with bounded independent scrolling and clear active state; workspace header with relevant title/context; mobile drawer/navigation with close, escape and focus return. Avoid redundant breadcrumbs/titles. |
| Data presentation | Correct units and locale formatting (INR and explicit price unit, date/time/source), visible model version and prediction type; distinguish observed, inferred, forecast and stale data. Real data only; unavailable or insufficient is not zero. |
| Motion | Short, subtle transitions tied to action feedback; respect reduced-motion preference. Avoid endless decorative animation and excessive card effects. |

Write a shared component and token inventory before broad changes. Establish canonical screen templates (overview, field detail/map workspace, intelligence form/result, list/detail, conversation, account and error state). Build representative screens first, then roll through the product using the same tokens. Prefer CSS semantic tokens over scattering literal colors. Keep one design system and existing codebase; choose any new dependency only after accessibility, bundle-size and maintenance review.

## 4. Screen and capability plan

| Experience | Feature linkage | Target layout and workflow |
|---|---|---|
| Account, profile, sessions | F01 | Clear sign-in/registration and role choice, neutral verification/recovery feedback, account/security controls; loading during restoration, no duplicate refresh or stale account UI. |
| Farmer and buyer dashboards | F02, F17 | Role-specific summary and quick actions, recent real activity; farmer selected field context and next actions, buyer recent inquiries/listings/messages; time/source filters and honest empty totals. |
| Field-first GIS | F03, F04, F17 | Map plus accessible synchronized field/farm list, field selection, edit/draw/validate/save, computed area and units, crop-cycle and observation timeline; owner-scoped history, archive confirmation, map tile/geometry errors. On mobile provide map/list toggle and reachable controls. |
| Weather, observed mandi and proximity | F08-F10, F12 | Source/date/freshness, location selection, forecast cards and observed price trend/table, location filter/radius list/map; stale, no source, disabled and missing-coordinates states. Do not imply precise private field location is public. |
| Marketplace | F11-F16, F23 | Browse filters/sort, price/units/quantity/location, accessible listing photos, seller and buyer detail, farmer create/edit/publish/archive, participant inquiry status and messages. Favorites, multi-image, reservation/order and post-transaction review only per original TARGET/R2 policy and real backend contracts. |
| Messaging and notifications | F13, F14 | Desktop thread list and conversation detail, mobile single-pane/back, readable timestamps, newest page plus older-message prepend without scroll jump, unread/read state, message send/retry and participant-safe context. Notification deep links and mark-read controls. |
| Analytics | F17 | Real scoped KPIs, chart/table alternatives, transparent metric definitions/filters/period and missing data; use consistent numbers and units. |
| Knowledge and administration | F18-F20 | Secure moderation/audit and source status; cited search/retrieval, insufficient-evidence answer state, citation links and optional grounded answer per approval and runtime availability. |
| Accessibility, responsive release and future scope | F21-F27 | Critical flows have visual/keyboard/mobile and error-state checks. F22 payments/escrow, F23 conditional reviews, F25 translation/offline/PWA/notification extensions, F26 sensors/remote sensing and F27 advanced business remain at the master's recorded priority; no phantom UI or reprioritization. |

## 5. All six ML experiences

Use one shared accessible intelligence template: contextual input fields with units, validation and supported ranges, clear submit/loading state, result heading/primary value, confidence or uncertainty only as genuinely provided, limitations, provenance/model version, and persisted history where implemented. Never display probability as guaranteed agronomic outcome. Inputs conform to actual validated schemas; omit absent features rather than invent defaults.

| Module | Planned user experience | Dependency and guard |
|---|---|---|
| M01 Crop Recommendation (F05) | Existing soil/weather measurements with units, ranked recommended crops and probabilities, explanation where available, selected field and saved result. | Preserve trained model and exact input contract; field/history integration in R02/R03. UI-01 open. |
| M02 Fertilizer Recommendation (F06) | Existing supported district/crop/soil inputs, N/P/K/pH/rainfall/temp with units, recommended fertilizer and model confidence, caution and save/history. | Preserve exact category names and schema; do not infer dosage from a fertilizer class. UI-02 open. |
| M03 Plant Disease Detection (F07) | Image selection/preview, accessible upload progress and retry, crop/disease result, uncertainty/unsupported-image caveat, Grad-CAM with textual equivalent, optional geotag and save to field observation. | Owner training in Google Colab as of 27 Dec; do not interrupt. Requires actual frozen model, held-out evaluation, exported artifact and API before enabling. No manufactured result or heatmap. |
| M04 Yield Prediction (F24) | Supported region/crop/season inputs, output value and exact yield unit, scope/uncertainty and history; clarify whether aggregate regional estimate is not individual-farm prediction. | Qualified dataset, split/evaluation, model and API; field context only as contract permits. |
| M05 Irrigation Intelligence (F24) | Pre-decision observed field/soil/weather conditions, explicit measurement units, bounded output/uncertainty, agronomic limitations, safe action context and history. | Defensible measured target and supported inputs, qualified model, guard rules; do not confuse observed behavior with optimal water prescription. |
| M06 Mandi Price Forecasting (F24) | Selected market/commodity/variety/unit, historical series and forecast visually separate, issue/cutoff/horizon, interval when validated, insufficient-history and stale-source states. | R05 normalized observed prices/historical source; qualified chronological backtest and M06 inference; no fabricated live price or field geometry requirement. |

All six remain mandatory as defined in the master scope. M01/M02 rendered predictions were owner-verified under R01; this is not field-history acceptance, M03 qualification, or six-model release completion.

## 6. Responsive, accessibility and interaction acceptance

- Test proposed layout targets around 360/390px phone widths, 768px tablet, 1280/1440px desktop and short viewport heights (including 200% zoom). Design fluidly rather than assuming fixed devices. No unintentional page horizontal scroll, clipped sidebar content, modal traps or overlapping labels. Tables/maps may have controlled internal scrolling with alternatives.
- Target WCAG AA: 4.5:1 normal text, 3:1 large text and 3:1 applicable non-text UI contrast; measure rendered colors, do not infer from palette. Provide visible keyboard focus, semantic landmarks/headings, label associations and accessible names; keyboard-accessible map alternatives, chart summaries and image/heatmap text equivalent. Check screen reader announcement of important state changes, modal focus return, reduced motion and reasonable touch sizes.
- State inventory for every flow: initial/empty, loading, success, error with useful retry, invalid field, disabled/unsupported, expired login, forbidden, stale/partial/low connectivity, optimistic action only where recoverable, destructive confirmation. Disable duplicate submits but never leave controls stuck. Success only after API confirmation. Do not block other dashboard panels for a single provider error.
- Check field selection persists across relevant pages and is validated by API; preserve correct roles after reload/logout. No refresh token exposure or weakening of authorization/cookie/session protections.
- Test actual backend and fixture data, not design-only mock predictions. Visual and keyboard checks must include both real test accounts, all currently enabled intelligence pages, marketplace, chat, GIS and data source fallback. Add component tests for semantics, form validation, empty/error/disabled states and role navigation; automated a11y checks complement, not replace rendered contrast/keyboard review.
- Evidence packet: exact viewport/browser, screen/action, result/status, screenshots with no secrets/private data, issues and retest results, measured contrast where relevant and focus/keyboard inspection. Verify both UI-01/02 results and UI-03 short viewport scroll explicitly. No accessibility certification from R01 functional acceptance alone.

## 7. Dependency-ordered design rollout

1. **After R01 reviewed checkpoint, with separate approval:** address UI-01/02/03 as bounded accessible UI fixes; establish tokens and component inventory, not an app-wide rewrite. Coordinate with upcoming R02 so existing navigation and protected routes continue to work.
2. **R02 field-first GIS:** field list/detail, editable geometry, timeline and dashboard context; freeze shared field/history contract before connecting ML forms. Align shell and components with the design system as those files are touched.
3. **R03 M01/M02:** field-linked forms, result/history and accessibility after field contract. **R04 independent:** model artifact work and source feasibility may proceed in parallel without modifying frontend/shared schema; owner M03 Colab job remains untouched.
4. **R05/R06:** weather/mandi/proximity and marketplace/inquiry/messaging, using verified data sources, public location consent and real transactions. Serialize overlapping shared schema/router work.
5. **R07:** analytics, knowledge/admin per approved policy and source readiness; do not create placeholder capability.
6. **R08:** integrate M03-M06 only after qualified artifacts/contracts available; reconcile design consistency across all six model flows and platform. Repeat responsive/accessibility checks on real integrated views.
7. **R09/R10:** full release-candidate UX/functional/security evidence, unresolved blockers triaged per master; only approved release proceeds to deployment. No redesign is allowed to silently replace/omit F01-F27/R02-R10 or any six-model requirement.

The complete redesign is a separately reviewed implementation backlog. No visual mockup, CSS change, application component, API, model run or migration was produced in this documentation-only task.
