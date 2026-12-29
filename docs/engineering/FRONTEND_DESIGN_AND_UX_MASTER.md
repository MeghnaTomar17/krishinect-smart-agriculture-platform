# KrishiNect — Frontend Design & UX Master

**Product:** AI-powered smart agriculture and farmer ecosystem\
**Owner:** Meghna Tomar\
**Version:** 1.0 — design and execution specification\
**Date:** 27 December 2026 (IST)\
**Companion to:** `KrishiNect_Product_Development_Master_FINAL.md` v2.0, particularly §§2–3, 16, 19, 22–24\
**Recommended repository destination:** `docs/engineering/FRONTEND_DESIGN_AND_UX_MASTER.md`\
**Proposed release target (not a commitment):** functional freeze on 29 December; deployment and acceptance on 30–31 December.\
**Audience:** owner, Claude (platform/frontend), Codex (ML integration and regression), ChatGPT (product and UX review).

> This is a frontend-specific execution overlay, not a replacement for the product master, actual repository roadmap, or engineering acceptance gates. The existing implementation is the foundation. Preserve functioning integrations and verified security. All six agricultural model modules remain December MUST scope. The visual system, layout dimensions and component names below are proposed defaults for owner review; they are not claims about code already written. Audit the actual repository before changing it.

## 1. Direction and product identity

KrishiNect should feel like a credible agricultural SaaS product that could support a real pilot or startup, not a collection of disconnected ML demos. The visual language is **field-first, grounded, editorial, warm and precise**. A farmer's field is the anchor connecting the map, observations, crop cycle, recommendations, weather and market decisions. Buyers experience the same product identity through a more commercial discovery and inquiry workflow.

### Design principles

1. **Make the next action obvious.** “Draw a field,” “Run crop recommendation,” “Send inquiry” are stronger than ambiguous icons.
2. **Be visually premium through restraint.** Clear typography, intentional whitespace, crisp alignment, subtle depth, quality imagery, excellent contrast. No gratuitous gradients, floating abstract shapes, generic AI badges, decorative section numbering or excessive card grids.
3. **Prioritize evidence over decoration.** Actual data, units, times, sources, confidence limitations, saved history and useful chart explanations.
4. **Design for farmers on mobile and slow networks.** Large controls, plain language, lightweight pages and resilient forms. Desktop must remain excellent for power users.
5. **Use one visual language across all roles.** Farmer and buyer dashboards differ by tasks rather than arbitrary colors or unrelated layouts.
6. **Be trustworthy.** No fake metrics, synthetic market data presented as real, guaranteed outcomes, hidden permissions or fabricated onboarding/revenue claims.
7. **Preserve security and business rules.** UI route guards complement, never replace, backend authorization.

### Boundaries

- Redesign does not require a new frontend framework, router, global state system, component suite, backend API, database or training pipeline.
- Keep React, TypeScript, Vite and the currently installed styling, map, chart and test libraries where they meet requirements. Verify their actual versions and implementation before choosing replacements.
- No exact reproduction of an existing proprietary product or its branding. Original KrishiNect design.
- No new paid dependencies or mandatory external design service without owner approval.
- Future features remain future features; polish must not change feature priority or disguise missing capability.
- Full theme switching, advanced motion, offline sync and full multilingual translation are not December prerequisites. Light theme first; accessible dark theme only if time and approved scope allow.

## 2. Baseline, observed defects and release priority

### 2.1 Latest observed development evidence

- Owner reports 230 passing automated platform tests after the R01 session-persistence correction (106 backend security, 59 backend integration, 45 frontend, 13 M01, 7 M02). The 59 integration tests ran twice; do not double-count them.
- Owner confirmed B01–B09 user-facing acceptance actions, including reloads, farmer/buyer marketplace and conversation flows, and API denial status 403/401. G1 is accepted in the owner-approved R01 checkpoint `762c162`; direct service-log HTTP 200 correlation was not supplied and is not claimed.
- On actual recommendation screens, M01 displayed Rice, 69.7% model confidence; M02 displayed 19:19:19 NPK, 55.3% model confidence. These are particular test inputs and outputs, not population performance metrics or recommended default answers.
- M03 owner-provided Colab outputs report the selected custom CNN, best validation epoch 18; held-out accuracy 98.54% and macro-F1 98.11% on frozen PlantVillage split. Export candidate hashes were supplied by the owner; local verification is recorded separately in the M03 handoff. Local CPU export compatibility was subsequently verified; TorchScript deprecation and production compatibility remain release concerns. No claim of field-image accuracy or deployed integration.
- M04–M06 remain mandatory; source/model/serving status must be verified from current handoff, not assumed.
- Existing GIS, field history, price provenance, marketplace proximity, inquiries and other partial capabilities must still satisfy their product master contracts.

### 2.2 Design defect register

| ID | Evidence | Priority | Required correction | Acceptance |
|---|---|---|---|---|
| UI-01 | Crop result “Rice” appears dark green on a dark-green result card | P1 readability | Use an on-dark foreground token for all result heading, icons and links; or use light card surface | Readable at supported sizes and contrast measured; no inherited incompatible text color |
| UI-02 | Fertilizer result “19:19:19 NPK” has the same poor contrast | P1 readability | Use common result component and correct theme tokens | Entire result legible, including heading, version and retry |
| UI-03 | Owner reports farmer sidebar does not scroll independently | P1 usability; P0 if routes inaccessible | Audit shell flex/grid height, overflow ancestors, sticky header/footer, nav focus and mobile drawer scroll | Every nav item reachable at short viewport, 200% zoom and keyboard; main content scroll independent; no hidden routes |
| UI-04 | Messaging screenshot suggests a light sender label on pale bubble; investigate | P1 if verified | Inspect typography/color inheritance and incoming/outgoing contrast | Names, times, body and unread state remain readable |
| UI-05 | React Router development warnings observed | P2 engineering audit | Identify version and compatibility; avoid migration solely for console cosmetics | No unexpected console errors in production; document nonblocking warnings |

**P0** blocks critical workflow/auth/privacy/access; fix immediately. **P1** mandatory usability/accessibility or release-polish requirement. **P2** improvement after P0/P1; do not consume deployment reserve.

Maintain this register with reproduction viewport, route, role, before/after evidence, affected component, commit, test and owner acceptance. Keep actual test credentials, user identifiers, precise field coordinates and tokens out of screenshots. Add newly observed defects rather than rewriting history.

## 3. Proposed visual system

### 3.1 Color palette and semantic tokens

Use CSS custom properties or existing design-token mechanism. Do not scatter literal color values throughout components. These proposed colors need contrast verification against their actual pairing and opacity.

| Role | Proposed value | Usage |
|---|---|---|
| Canvas | #F6F5EF | warm page background |
| Surface | #FFFFFF | cards, forms, drawers |
| Muted surface | #EDF2EB | subtle section and secondary controls |
| Ink | #142D25 | body/heading text |
| Muted ink | #51645A | secondary information, still readable |
| Border | #D7E0D7 | dividers and input borders |
| Brand dark | #164737 | sidebar accent, primary button/dark result |
| Brand | #24644E | interaction/links |
| Brand soft | #E4F0E7 | selected navigation |
| Leaf accent | #D5E6AC | select highlights or on-dark secondary text |
| On-dark | #FFFFFF | result titles and primary text |
| Success ink / surface | #216746 / #E4F3E8 | saved / healthy / successful |
| Warning ink / surface | #80530E / #FFF2D6 | stale data, attention |
| Danger ink / surface | #A12D32 / #FDE9E8 | failed mutation / destructive / error |
| Info ink / surface | #245B84 / #E8F1FA | contextual info |
| Focus | #155C92 | visible focus indicator |

Use status text/icons as well as color. Dark result cards should inherit a dedicated on-dark token across titles, body, metadata and links; do not force globally dark headings via CSS specificity. Use neutral borders on inputs with sufficiently visible focus/error states. Check WCAG AA contrast targets (4.5:1 for normal text, 3:1 large text; applicable UI component boundaries/focus 3:1) with actual rendered colors; do not claim compliance before audit.

### 3.2 Typography

- Use a quality, available, licensed sans-serif with strong numerals and legible Indian names (e.g., existing font if suitable; candidate Manrope or Inter with system fallback). Avoid an external font dependency on every route; self-host a limited licensed subset if useful.
- Product wordmark/logo remains recognizable. Use display typography only for hero or major headings, not every card.
- Proposed scale: display 40–52 px desktop / 30–36 mobile; page title 28–32 / 24–28; H2 22–24; H3 17–19; body 15–16; caption 12–13. Line height ~1.45–1.6 body, 1.15–1.3 headings.
- Use tabular numerals for prices, areas, model metrics, weather readings and tables. Maintain locale-aware INR and explicit units.
- Never truncate warning details or user-provided names without access to full text.

### 3.3 Spacing, sizing and depth

- Base 4 px spacing; common gaps 8/12/16/24/32/48. Page gutters 16 px mobile, 24 px tablet, 32 px desktop; align to an intentional grid.
- Cards 12–16 px radius, dialogs 16–20 px, fields 8–10 px; avoid pill-shaped every control. One border or soft shadow, not both excessively.
- Desktop shell sidebar about 248–264 px; optional collapsed compact rail only if accessible tooltips and labels. Main area fluid, forms max width roughly 760–900 px when suitable; data maps and dense tables may span full width.
- Header 56–64 px with page context and key account controls, mobile header compact. Touch targets aim for at least 44×44 px, adequate spacing.
- Primary button clear high contrast; secondary outlined/quiet; destructive explicitly labeled. Disabled visibly distinct with explanation when needed.
- Motion 120–200 ms purposeful feedback; honor reduced-motion preference; no automatic looping animations or heavy introductory transitions.

### 3.4 Imagery and identity

- Use authentic licensed or generated agriculture photos for public landing, crop imagery where relevant, and restrained onboarding. Prefer real-looking images of field rows, leaves, irrigation and harvested produce; avoid synthetic dashboards in marketing screenshots.
- Actual user listing or disease imagery takes precedence over generic assets. Never show stock produce as evidence of a specific listing; placeholder clearly differentiated.
- Keep imagery local/optimized where rights permit, appropriate sizes and alt text. Lazy-load below fold; maintain aspect ratio to avoid layout shift. No random image API in production and no license ambiguity.
- Map tiles are functional provider assets, not decoration; keep attribution and licensing. No public field imagery or exact location without consent.
- Use consistent existing icon library; icons support labels, not replace them. Limit decorative badges, gradients and illustrations.

## 4. Information architecture and application shell

Preserve actual routes. The names below are logical groups, not instructions to invent duplicate routes. Reconcile router definitions with product master §16 and R00 audit.

| Role | Primary navigation (suggested groups) | Context actions |
|---|---|---|
| Farmer | Overview; Farms & fields; Crop intelligence (M01–M05); Weather & mandi (M06); Marketplace / My listings; Inquiries; Messages; Notifications; Analytics; Knowledge (if approved) | Add field, field selector, new prediction, create listing |
| Buyer | Overview; Marketplace; Nearby markets; Inquiries; Saved listings if approved; Messages; Notifications; Analytics as supported | Search produce, set radius, message seller |
| Admin | Overview; Moderation; Categories/data sources; Audit if authorized | Review, reasoned state change, access-controlled export only if approved |
| Visitor | Landing; Product capabilities; Permitted marketplace/mandi discovery; Account entry | Sign in, create farmer/buyer account |

### Shell implementation contract

- Desktop: independent sidebar navigation and content scroll. Sidebar footer (account or collapse) must not obscure last item; long menus scroll in a correctly bounded container. Common approach: grid/flex shell with viewport-relative height, `min-height:0` on shrinkable flex children and `overflow-y:auto` on intended nav region; adopt only after inspecting actual layout. Account for safe-area, short height and browser zoom; avoid double-scroll traps.
- Mobile/tablet: drawer or compact nav that closes on navigation, scrolls itself, traps focus only while open, restores focus on close and responds to Escape/outside action appropriately. Body scroll lock must be released. Use real navigation labels.
- Active route visibly marked and announced; deep link works after refresh; breadcrumbs only where actually clarifying hierarchy (farm → field → observation).
- Header: context (e.g. selected field), useful actions, notifications/account; no decorative search unless backed by working search.
- Dashboard cards clickable only if they navigate to meaningful routes; avoid nested conflicting interactive controls. Empty data never masquerades as zeros unless actual zero.
- Unauthorized routes must show a safe redirect/403, not stale previous-role content. Avoid reloading the auth context due to visual refactors. Preserve refresh single-flight/session rotation fix and account isolation.

## 5. Screen-by-screen specification

All screens use shared loading, empty, error, stale, unauthorized and success states in §7. No placeholder data in release mode. Every F01–F27 capability is tracked in §11.

### 5.1 Public landing and account lifecycle (F01, F21)

**Landing:** original restrained hero with real farm imagery, clear promise, primary CTA “Get started” and secondary sign-in. Demonstrate product workflow in a compact visual (map → intelligence → market), use actual capabilities and factual limitations. Show roles explicitly; no fake testimonials, rankings, user counts, accuracy guarantees or invented partner logos. Marketing metrics only with recorded evidence and context.

**Authentication:** consistent sign-in/register role selection, two role descriptions, labels not placeholder-only, error on correct field, password visibility toggle, keyboard submit, progress/disabled state, clear verification/reset flow. Use existing auth handlers, HttpOnly cookie, CSRF and refresh path; no credentials or tokens in storage introduced by design. Verify reload, expired/revoked sessions, logout, separate-role account behavior and cross-tab behavior if relevant. Profile and privacy preferences use existing update contracts; no private coordinates displayed to other users.

### 5.2 Farmer overview and buyer overview (F02, F17)

**Farmer:** header “Your farm at a glance” or actual selected farm; quick action context, overview with actual field count/area/crop cycle, latest field activity, current weather with freshness, active listing/inquiry count, newest advisory/result if available. Prefer purposeful two-column desktop layout: main field/activity panel and secondary contextual weather/market. On mobile prioritize current task rather than multiple dense stats. First-use empty state links to create farm/field; no fabricated charts.

**Buyer:** discovery entry and search, actual recent/active inquiries, saved listings if supported, relevant public location, conversation activity and real marketplace summary. No revenue or volume unless genuine data supports defined metrics. Distinguish a saved item, inquiry and accepted order.

### 5.3 Farms, fields and GIS workspace (F03, F04, F10, F12)

- Farm list: searchable cards/list with area, field count and last update where known; create/edit/archive; distinguish farm vs individual field.
- GIS workspace: map-forward split layout on desktop, full-width map and expandable list/detail on mobile. Toolbar with draw/edit/delete draft, fit boundary, layers and explicit save/cancel. Keep controls visible over map and avoid hidden attribution. Provide list alternative and keyboard-accessible coordinate/detail interaction.
- Field drawing: instructions, vertex editing, polygon validation error tied to geometry, server-computed area after save; hectares/acres consistent with canonical units; draft and persisted geometry styled differently. Warn on unsaved changes. No decorative map pretending to be spatial features.
- Field detail: identity/name, actual area and location policy, crop cycle, editable observed soil/crop inputs with dates/sources, latest weather, model history, observations/activity timeline. Direct actions “Run crop recommendation”, “Check leaf health”, etc. carry field context but server revalidates owner.
- Geotag observations have private position, preview, optional permission and explicit save/delete. Public marketplace proximity uses distinct consented listing location, never private farm geometry.
- Maps and nearby results: user chooses location/radius; manual entry available if device permission denied; show units, no coords means no invented distance; list and map selection synchronized, empty/out-of-region/stale state with meaningful recovery. Do not expose exact private field boundaries through buyer screen or image metadata.

### 5.4 Shared ML intelligence design (M01–M06; F05–F07, F24)

Make all six feel like one intelligence suite without forcing identical input forms or results.

**Shared pattern:** field/series context → purpose and supported inputs → form with exact units → validation → submit → processing state with cancel where supported → result with version, inputs and limitations → save/link to history if supported → review past result. Responsive result layout: primary output prominent, secondary evidence and next steps, detailed technical metadata collapsible. Model confidence is not automatically calibrated real-world probability. Show unavailable uncertainty explicitly; never fabricate confidence intervals, confidence percentages, feature attribution or rankings.

| Module | Inputs and interaction | Result design and safeguards |
|---|---|---|
| M01 Crop | Exact existing N/P/K, temperature, humidity, pH and rainfall contract; optional authorized field context; distinguish observed vs provider values | Top crop and alternatives, actual scores, validated explanation/SHAP if available, model version and date; no guaranteed yield; save result/history |
| M02 Fertilizer | Exact district, soil color, crop and numeric input schema; explicit units; no guessed defaults | Predicted fertilizer class, score and limits, model version; do not imply dosage or agronomic prescription from a classification alone; link field history |
| M03 Disease | Supported image upload/camera selection, preview, file validation, optional field/geotag, retry; source rights and private image handling | Crop, healthy/disease class, score, actual Grad-CAM alongside original and text equivalent, label that heatmap indicates model attention not diagnosis/localized lesion; supported classes, domain shift warning and professional follow-up; save observation |
| M04 Yield | Supported crop/region/season and measured features with units, field association and availability guards | Predicted yield with unit/coverage, comparison only against genuine baseline, validated uncertainty if available; distinguish yield estimate vs actual harvest; unsupported combinations explicit |
| M05 Irrigation | Measured soil/weather/crop context exactly as trained; missing input state instead of guessed labels | Qualified irrigation need/quantity/type as actual artifact defines; uncertainty/guardrail text, no false automated control or water-use guarantee; save advisory |
| M06 Mandi forecast | Select commodity/market/unit/series with valid history; forecast horizon as supported | Observed history solid line, forecast dashed line and validated interval when available, cutoff and issued date, source, units, missing series handling, no promised returns or “live” label for historic values |

**M03 specific evidence:** current candidate's held-out PlantVillage results can appear in model information/detail with dataset, 38 classes, test size 7,860 and limitations. Do not place 98.54% as an individual diagnosis confidence or general field guarantee. Use human-friendly class labels while preserving exact mapping in storage/API. Grad-CAM must be generated by actual selected model and correct preprocessing; show neutral unavailable state if serving not implemented. Export/serving parity and model route still to be verified.

**Histories:** filters by field/type/time where supported, original inputs and version available, no silent re-inference. Archived fields remain visible to authorized users according to product policy. If a result is not saved, distinguish from saved record. Preserve service adapter errors and idempotency: double click does not cause duplicates; timeout message gives clear retry choice. Forms retain user entries on recoverable error, but never retain another user's data.

### 5.5 Weather and mandi intelligence (F08–F10, F24)

- Weather: weather summary + actual forecast panels, location and provider, observed/forecast time, freshness and stale/disabled state, relevant local advisory from approved rules; do not infer unsupported conditions. Forecast chart only when units/time data exist. Partial provider failure must not erase field/history UI.
- Mandi: commodity, market, date, comparable unit filters, actual price table/history, nearby list/map, source/market location and observation dates. Keep observed price, imported historic and M06 forecast clearly distinct. Don't plot invented points across missing dates or compare units with no validated conversion.
- Responsive chart accessibility via data table/summary, legend, explicit time/units, tooltip plus keyboard/text access. No meaningless smoothing, dual axis or decorative donut for trend.

### 5.6 Marketplace, listing lifecycle and buyer inquiries (F11–F16, F23)

- Browse: real search/filter/sort, location radius if approved, helpful empty state and pagination, cards or list with actual produce image or labeled placeholder, crop/title, price per unit, available quantity and applicable coarse locality. Prefer consistent media ratio; sparse real cards better than filled synthetic categories.
- Listing detail: actual seller public info, item details, price, quantity/unit, status, availability, media, inquiry or message action. Do not present private farm details or contact information beyond policy.
- Farmer listing form: group produce details, quantity and price, availability, public location consent, photos with preview/validation and final publish. Distinguish draft/save/publish, edits, archive/sold-out according to real states. Show server errors, prevent duplicate submits.
- My Listings: active/draft/closed filters, status, date, quantities, action menu, empty state. Owner-only edit/publish/archive; verify direct URL and server denial for buyer/nonowner.
- Inquiry/request detail: structured quantity and message, confirmation, role-specific allowed transitions, status timeline, timestamps, actionable error if stock/liveness changes. Do not present inquiry as completed sale. No checkout/payment, reservation or ratings unless approved and truly implemented with proper lifecycle validations.
- Favorites, rich grading/multiple images and accepted-order flows are TARGET/conditional as in master. Reviews/disputes and payments are future unless explicitly re-scoped. Hide unsupported controls rather than simulate.

### 5.7 Messaging and notifications (F13)

- Desktop two-pane thread list and conversation; mobile thread list → conversation with clear back. Thread row has actual participant, preview and timestamp; unread status accessible.
- Conversation bubbles readable for both sender and receiver; show name only where useful, time and delivery/read state only when backed by actual state. Input clear label, submit button, pending/error and retry; avoid fake typing indicators.
- Preserve newest-page then chronologically ordered messages within visible page; prepend older pages without scroll jumps or duplicates. Do not change cursor semantics. Maintain participant guard, session cleanup and request cancellation.
- Notification inbox with actual event category, time, unread and read actions; links to authorized record, sensible behavior if record unavailable. Counts based on actual server data, not decorative badges.
- Never leak messages or notifications between accounts (including delayed responses after logout).

### 5.8 Analytics, knowledge and admin (F17–F20)

- Farmer analytics: field area, crop cycles, observation/recommendation activity, listings and actual inquiry status; charts only when definition and real source known. Label period and units; provide empty states and accessible data summaries.
- Buyer analytics: real request/discovery activity if supported; no fabricated spend or orders. Admin separately authorized, never shared customer UI with hidden tabs as only protection.
- Knowledge hub: approved corpus search, readable article and source citation/date, useful field-context links; grounded answer only if RAG implemented and retrieval citations available. Distinguish search from generated answer; show insufficient evidence rather than fabricated treatment.
- Admin: minimal role-only moderation queue, categories/source status and audit view if approved; reasoned action confirmation, prevent unsafe last-admin changes; avoid bulk private exposure. Operational metrics defined, source and timestamp visible.

### 5.9 Cross-cutting account, errors and settings (F01, F21, F25)

Use canonical not-found, unauthorized, unavailable, offline and unexpected-error screens, not raw stacks. Profile preferences and public location consent clearly differentiated. Full offline/PWA, SMS/push and regional translation are future scope unless owner separately approves. Plain language and localization-ready labels now; avoid hard-coded concatenated strings and formats. No new provider calls solely for design.

## 6. Component inventory and frontend engineering approach

Component names below are suggestions. Reuse existing counterparts rather than duplicating them.

| Layer | Candidates |
|---|---|
| Foundation | design tokens, type scale, button, input, select, textarea, checkbox/radio, link, icon, badge/status, divider |
| Layout | AppShell, SidebarNav, MobileDrawer, TopBar, PageHeader, ContentGrid, ContextHeader |
| Feedback | InlineError, ErrorBoundary, FormErrorSummary, Skeleton, EmptyState, StatusBanner, Toast, ConfirmDialog |
| Data | MetricCard, DataTable, FilterBar, SearchField, Pagination, ChartPanel, SourceFreshness, ResponsiveList |
| Domain | FieldSelector, FarmSummary, FieldTimeline, MapToolbar, GeometryStatus, LocationConsent, ObservationDetail, ListingCard, InquiryStatus |
| Intelligence | ModelForm, ResultCard, ConfidenceDisplay, PredictionHistory, ModelInfo, ImageUpload, GradCamViewer, ForecastChart |
| Communication | ThreadList, MessageBubble, MessageComposer, NotificationItem, UnreadIndicator |

- Audit CSS structure and class specificity; move tokens/semantic styles gradually; avoid wholesale DOM rewrites. Keep native elements for semantics and existing component conventions.
- Preserve API service clients, typed DTOs, query/cache keys and auth providers. Presentation components receive typed data; adapters preserve exact backend shapes. Do not guess unknown fields or parse arbitrary display strings into model inputs.
- If adopting a chart/map/component dependency, compare current stack first, document bundle impact, license and compatibility; a small shared wrapper beats multiple stacks.
- Fetch only relevant data after authorization; scope caches by user/field/series. Cancel obsolete requests and avoid races when navigation/role changes. Keep auth single-flight across bootstrap and interceptor, production secure cookie and existing security behavior.
- Use route-level lazy loading for map/chart/large ML detail if existing tooling supports it. Keep rendering responsive with many records via actual pagination; avoid unbounded client list downloads.
- Preserve backend authority for permissions, geometry, price units, category validation and model results. Disabled controls are not authorization.
- No storage of refresh tokens or user secrets in JS persistent storage; no analytics SDK/third-party requests without privacy review.
- Never modify model artifacts, notebooks or production ML inference code merely to achieve prettier screen output.

## 7. Required state and behavior matrix

| State | Visual/interaction behavior |
|---|---|
| Initial load | skeleton matching stable layout or labeled progress, not fake zero |
| Empty | short explanation + one relevant create/filter/reset action |
| Partial | show available sections and separate failed/unavailable panels |
| Stale | visible timestamp, source and stale label; refresh if meaningful |
| Validation | inline field errors plus focus/summary for long forms; keep values |
| Submitting | disabled duplicate submit, progress, no fabricated success |
| Success | only after real API response, saved state and next action |
| Retryable error | bounded retry, preserve safe inputs, actual error context |
| Auth expired | shared refresh flow or sign-in, no wrong-account data |
| Forbidden | safe 403 or appropriate route redirect; no record leakage |
| Offline | honest offline message; retry once connectivity returns; no phantom writes |
| Unsupported | explicit limitation or hide incomplete capability, no dummy predictions |
| Destructive | confirmation with consequence for archive/delete/logout if necessary |

Charts: distinguish zero vs missing, observed vs forecast, real vs demo. Inputs: labels plus units, accessible hints and required marker; numeric types/ranges follow server contract. File inputs: preview, accepted formats/sizes, error, cancel/retry. Dialogs: focus trap/restore, Escape behavior, no nested dialog traps. Notifications: appropriate live regions, do not announce every poll. Preserve mobile input focus and scroll restoration.

## 8. Responsive and accessibility gate

Test at 360, 390, 768, 1024, 1280 and 1440 px widths plus short viewport height (e.g., 600 px) and 200% browser zoom. These are proposed QA viewports, not fixed CSS requirements.

- Global: no unintended horizontal overflow, hidden actions or clipped text. Data table may use labeled horizontal scroll where necessary; keep row/action access; prefer stacked list where improves usability. Maps intentionally pan inside their own surface; avoid swallowing page scroll.
- Navbar regression: independent sidebar scroll, last link reachable with wheel/touch/Tab; header/account controls stay usable; main content scroll unaffected; drawer scroll works on mobile; responsive resize does not strand focus or body scroll lock.
- Keyboard: skip to content, logical order, visible focus, all links and forms usable, Escape closes dialog/drawer, focus returns. No tab stop on decorative cards.
- Contrast: audit result headings, message sender labels, placeholder/help text, links, error/disabled styles, focus and chart legends across selected/hover states. No status conveyed by color alone.
- Semantic structure: single meaningful H1, landmarks, form labels, accessible name for icon-only action, text equivalent for charts/map and Grad-CAM, meaningful image alt text, live region for important asynchronously changed state.
- Motion and touch: reduced motion, large hit areas, no hover-only controls. Check touch controls and map interaction on real phone if possible; emulation alone is not full device validation.
- Performance: measure existing bundle and route times, compare post-redesign without inventing metrics. Avoid unnecessary fonts/images, eager map bundles, UI thrash, decorative animation and excessive network calls.
- Accessibility scanner (existing tooling or approved lightweight addition) plus manual keyboard/contrast checks. Passing a scanner is not a complete compliance certificate.

## 9. Phase-wise plan — practical execution within deadline

The main R00–R10 plan remains authoritative. U00–U06 below are frontend work packages mapped into functional release milestones; do not create an independent waterfall that delays integration or consumes 30–31 December deployment reserve.

| Phase | Scope / dependency | Exit evidence | Suggested lead |
|---|---|---|---|
| U00 Audit and freeze | Before major redesign; read routes, components, styles, screenshots, tests, known defects; map F01–F27 and screen states | Route/component inventory, exact CSS ownership, baseline screenshots and approved direction; no source rewrite | Claude + owner |
| U01 Shell + tokens | After R01 secure baseline, address UI-01–03 as shared primitives; layout, nav, buttons, forms, feedback | Sidebar/contrast regression; responsive shell, component smoke, auth regression unchanged | Claude |
| U02 Core vertical slices | During R02/R03/R05/R06: field-first GIS and dashboards; marketplace, inquiry, communication; weather/mandi panels | Real API-integrated workflows, before/after visual evidence, state handling | Claude |
| U03 ML suite | R04 artifact/contracts + R08 service integration; shared ML form/result, six modules, histories/Grad-CAM/forecast | M01–M06 real rendering with correct units and errors, service tests, no placeholder predictions | Claude + Codex |
| U04 Remaining surfaces | R07 agreed analytics, knowledge, admin plus public/identity/profile polish | Real supported routes and role-specific UX; optional/unavailable clearly handled | Claude |
| U05 Consolidated polish | After functional slices; cross-screen consistency, responsive/contrast/performance, UI defects | Baseline regressions, viewport screenshots, a11y/manual checks, bug register resolution | Claude + owner |
| U06 Release acceptance | R09 freeze then R10 deployment; no new feature scope | Regression gates, production smoke, signed owner review, documented limitations | Owner + Claude |

**Timeboxing (suggested, not guarantee):**
- 27 Dec: finish R01 formal checkpoint; U00 + high-impact U01; apply shared system as GIS/marketplace functionality ships.
- 28 Dec: U02 and U03 alongside model/service work; avoid rebuilding already-correct pages.
- 29 Dec: finish all six integrations plus remaining approved features; bounded U04/U05 (prioritize sidebar, contrast, mobile, errors and critical flow). Feature + verification freeze; defer decorative enhancements openly if needed.
- 30–31 Dec: deployment, production acceptance, fixes only. No late redesign that jeopardizes deployment.

**Fallback if time tight:** preserve mandatory functionality and accessibility, ship cohesive shell/tokens, key screens and all six model UX states. Optional animation, dark theme, marketing ornament and advanced custom components can wait; do not silently remove M04/M05/M06 or required product workflows. Escalate genuine blockers to owner with evidence before changing release scope.

## 10. Acceptance and regression checklist

### Gate U-A — Existing foundation preserved
- [ ] Current Git baseline, dependencies, routes and screenshots recorded.
- [ ] R01 approved status and latest tests recorded; avoid duplicate test counts.
- [ ] Farmer/buyer registration/login/session refresh/logout/revocation and profile behavior unchanged.
- [ ] Reload repeatedly in separate browser profiles; one successful shared refresh per restore as appropriate; no unexpected redirects or cross-role data.
- [ ] Buyer direct model POST 403, anonymous 401, no upstream inference on denied requests.
- [ ] Existing M01/M02 schemas and original checksums unchanged; real UI/API/service calls succeed.
- [ ] No development DB mutation during test; use current documented disposable target.

### Gate U-B — Field-first and model usability
- [ ] New farmer empty dashboard → farm → draw/edit/save valid field; persisted server area, role isolation.
- [ ] Invalid geometry and missing permissions display correct message; mobile map controls reachable.
- [ ] Select field → M01/M02/M03/M04/M05 result with actual units/context, save and history where supported; errors and unknown inputs handled.
- [ ] M03 original image + real prediction + Grad-CAM if available, domain limitations and private geotag; CPU serving verified.
- [ ] M04 yield and M05 irrigation only on supported inputs, no false certainty.
- [ ] M06 observed/forecast series, horizon/cutoff, actual provenance and valid units; unsupported series empty.
- [ ] Weather and market partial failures do not erase unrelated data.
- [ ] Field history/archive follows policy; no unauthorized private boundaries.

### Gate U-C — Marketplace, communication, other roles
- [ ] Farmer create/edit/publish and reload persisted listing; buyer search/detail/proximity with permitted location, no private farm coordinates.
- [ ] Buyer inquiry → farmer response/status and authorized participants; no fabricated transactions.
- [ ] Message order/newest-page and older-page prepend; no duplicate/gap; read state and notification counts real.
- [ ] Authenticated vs anonymous vs forbidden routes verified; logout then new login, no stale previous account.
- [ ] Analytics real definitions/periods; knowledge/admin only if approved and backed by real APIs/permissions.

### Gate U-D — Design and accessibility
- [ ] UI-01, UI-02 measured contrast corrected; UI-03 sidebar scroll verified on short desktop and mobile; UI-04 investigation resolved/documented.
- [ ] All key workflows tested at target viewports and zoom; no inaccessible navigation, clipped controls or overlapping fixed elements.
- [ ] Real keyboard and focus tests, dialogs/drawer, status text, forms, upload and map list alternative.
- [ ] Loading/empty/error/no-data/unsupported/stale states for each important screen.
- [ ] No fake content, dummy actions, unnecessary decorative text, missing units or unlabeled source times.
- [ ] Photos/icons consistent, licensed/relevant, optimized, alt text appropriate; secret-free screenshots.
- [ ] Before/after visual review for core dashboard, GIS, each model page, marketplace, messages and login; owner feedback tracked.

### Gate U-E — Engineering release
- [ ] TypeScript compile, lint, production build and relevant existing frontend regression suite pass.
- [ ] Add tests for shared controls, scrollable shell where feasible, states, auth/role protection, result mapping and timeout/retry.
- [ ] Backend/security/integration and real ML tests rerun for impacted behavior; record counts and scope, never skip required gate to meet deadline.
- [ ] Local full workflow with real disposable accounts, redacted network evidence, real service logs; production smoke after deployment.
- [ ] No secrets, datasets, checkpoints, generated build files or uploads staged inadvertently. Git diff reviewed, scoped commits, clean intended working tree.
- [ ] No production breaking API, migration or model changes under visual-only commit.
- [ ] Release blockers resolved or owner explicitly accepts documented limitation consistent with scope. No unapproved feature removals.

## 11. Complete product scope reconciliation (F01–F27)

| ID | Frontend surface | Dependency / policy |
|---|---|---|
| F01 | Account/roles/session lifecycle | MUST; R01 |
| F02 | Farmer/buyer overview | MUST; R01/R02/R06/R07 |
| F03 | Farm/field GIS | MUST; R02 |
| F04 | Crop cycle/observation timeline | MUST; R02 |
| F05 | M01 crop and history | MUST; R03/R08 |
| F06 | M02 fertilizer and history | MUST; R03/R08 |
| F07 | M03 disease/Grad-CAM/geotag | MUST; R04/R08 |
| F08 | Location weather/advisory | MUST capability, live provider conditional; R05 |
| F09 | Dated mandi data/trends | MUST capability, source conditional; R05 |
| F10 | Nearby mandi list/map | MUST; R05 |
| F11 | Marketplace, listing lifecycle/search/images | MUST; R06 |
| F12 | Location/radius listing discovery | MUST, consent; R05/R06 |
| F13 | Conversation/notification UI | MUST; R06 |
| F14 | Purchase request/inquiry | MUST; R06 |
| F15 | Favorites, grading, multi-image | TARGET if approved; R06 |
| F16 | Reservation/fulfillment/order states | TARGET conditional on policy and concurrency; R06 |
| F17 | Scoped analytics and timeline | MUST; R02/R07 |
| F18 | Admin/moderation/audit | TARGET, secure minimum required; R07 |
| F19 | Knowledge search/citations | TARGET; R07 |
| F20 | Grounded generative RAG | TARGET if runtime and evidence qualify; R07 |
| F21 | Responsive/a11y/security/deployment | MUST; U01–U06, R09/R10 |
| F22 | Payments, escrow, KYC, logistics | R2; do not simulate |
| F23 | Verified ratings/reviews/disputes | R2, conditional only after order policy |
| F24 | M04 yield, M05 irrigation, M06 forecast | all MUST; R04/R08 |
| F25 | Multilingual/offline/PWA/push/SMS | R2; plain language, mobile and localization-ready UI now |
| F26 | Satellite/NDVI/sensors/agronomist network | R2; no fake integrations |
| F27 | Farm finance/contracts/logistics operations | R2; separate discovery and approval |

All priorities inherited from final product master; do not treat TARGET as verified or R2 as current release. Six independent ML models; weather provider/rules and knowledge/RAG are separate systems.

## 12. Claude/Codex implementation instructions and handoff

### Start here

1. Read this document, the product master, repository roadmap, `docs/engineering/EXECUTION_PLAN.md`, `IMPLEMENTATION_LOG.md`, `DEVELOPMENT_HANDOFF.md`, R01 and R04 handoff.
2. Inspect `git status`, HEAD and existing frontend package/routes/styles/components/tests. Preserve owner changes and running ML artifacts. Do not reset, clean, force-push or stage unrelated changes.
3. Create exact route + component + defect reconciliation with file paths and actual dependencies; identify current data contract and outstanding states. Choose existing tools; propose replacements only with compelling evidence.
4. Build shared tokens and shell first in a small diff with screenshots, scroll/contrast checks and auth regressions; then redesign vertical slices as their data/backend becomes ready.
5. Keep every completed feature functional at each checkpoint. Use actual API and valid fixtures; do not add mock fallbacks to release build. Keep frontend design changes independent of model training and DB schema work.
6. Use one agent as owner of shared shell/token files; coordinate feature slices to avoid overlapping edits. Codex supports ML form/result contracts and tests; Claude leads platform and UI.
7. Each checkpoint: scoped files, changed behavior, tests executed, before/after screenshot locations, unresolved issues and explicit next task. Separate design-system, feature, model and documentation commits. Never stage generated outputs without review.
8. At handoff update master engineering log with exact commit hashes, current F01–F27 scope, UI defect status and G1–G5 gate and R00–R10 work-package status. Do not claim deployment, compliance or real-world model performance without evidence.

### Decision register (owner can revise)

| Decision | Default | Confirm before |
|---|---|---|
| Visual direction | grounded premium agricultural SaaS, green/warm neutral | U01 broad styling |
| Tokens/font/spacing | values proposed in §3; verify contrast/license | U01 |
| Dark theme and animation | optional, not gate | after core verified |
| Sidebar rail/collapse and mobile nav | use simplest accessible current behavior | U01 |
| Chart/map components | retain current libraries unless justified | U02 |
| Optional features | priorities from product master | implementation of TARGET |
| Provider imagery/tiles/font sourcing | approved license/privacy/usage | production |
| Deployment reserve | 30–31 Dec protected | any schedule expansion |

### Evidence references

- Product master v2.0, final version, 26 Dec 2026, §3 scope, §16 UI/UX, §19 testing, §22 phase plan. Source: owner Library file `KrishiNect_Product_Development_Master_FINAL.md`.
- Owner screenshots/reports during R01 browser acceptance (recommendation contrast, sidebar scroll report, auth refresh defect, authorized and denied model calls).
- Owner-provided Colab `selection.json`, `test_full.json` and export checksum message (27 Dec IST); model candidate is selected CNN, not a production acceptance claim.
- Current repository files and commits must be inspected by implementation agent; this document was prepared separately, without direct access to the Windows checkout. No application source files or actual project routes were changed.

**Final design target:** A coherent, original, trustworthy agricultural product with real data and field-centric workflows, visually premium across every supported role and all six intelligence modules. Protect product functionality and release deadline; visual polish is an engineering acceptance responsibility, not a substitute for it.

## Repository reconciliation

- UI-01: inspect `frontend/src/pages/recommendation/CropRecommendation.tsx`; UI-02: inspect `frontend/src/pages/recommendation/FertilizerRecommendation.tsx`; UI-03: inspect `frontend/src/layouts/DashboardLayout.tsx` and shared `frontend/src/index.css`. The owner observations are not independently measured, nor are these proven CSS causes. Preserve NPK punctuation and result metadata; verify sidebar keyboard access and mobile drawer/body scrolling.
- Target WCAG AA with actual rendered contrast, keyboard and screen-reader checks; test short viewport heights and 200% zoom. UI-04 and UI-05 remain observations to reproduce, not confirmed root causes.
- Follow the existing execution plan and product master for scope, conditional features, security, dependencies and approval gates. No redesign or application change is authorized here. M03 qualification and platform integration are separate checkpoints; R02 remains unstarted.

## Post-Claude stabilization reconciliation - 27 December 2026 IST

Supersedes the earlier unstarted R02 and branch-state notes without altering the design target or F01-F27 scope. Merged main 741f2b5 plus reviewed stabilization source implements current platform workflows. Owner confirmed smoke for authentication/session persistence, farm/field management and history, M01/M02 predictions, marketplace and messaging; unavailable-service handling and knowledge insufficient-evidence state were observed. Frontend 60 tests, TypeScript, ESLint and production build passed; no new suite executed during this closure. See [POST_CLAUDE_BROWSER_ACCEPTANCE.md](POST_CLAUDE_BROWSER_ACCEPTANCE.md) section 4 for exact evidence and unreported assertions.

- Existing frontend improvements: revision-aware field map editing, explicit prediction-history feedback, same-unit marketplace filters, public visitor routes and record-level mandi provenance. Automated regression evidence exists, but broad smoke does not attest each rendered behavior.
- UI-01/02 (prediction heading contrast) and UI-03 (independent sidebar scrolling) remain open acceptance items; no measured rendered contrast or scroll evidence supplied. UI-04/05 remain investigation items; no new root-cause or fix claims.
- U01 and later comprehensive premium redesign, full screen/role coverage, responsive/mobile/short-height/zoom, focus and keyboard/screen-reader checks, accessible map interactions and WCAG acceptance remain planned, not complete. Existing application functionality must be preserved. No redesign code changed during this closure.
- Live weather provider and approved real mandi data/knowledge corpus remain pending; show truthful empty/unavailable states. M03-M06 platform UI/integration acceptance remains pending. M04 standalone artifact verification is the next independent ML task, not a UI implementation task.

Retain all six ML module designs, F01-F27, R00-R10, proposed design system, responsive and interaction states. This functional stabilization signoff does not imply premium UI acceptance or G2-G5 release approval.

## M03 platform integration — 28 December 2026 IST

M03 farmer-only bounded multipart gateway, qualified response validation, private field-linked classification/optional geotag history, GIS observation map, Grad-CAM, approved knowledge lookup and farmer navigation implemented without new schema or model changes. 21 new warning-strict backend boundary tests passed (8.70s); full backend security 132 passed, 2 existing managed-Windows async skips (11.12s). Actual hash-verified validation image direct and adapter HTTP ASGI responses matched exactly with and without Grad-CAM: Apple___Apple_scab, 0.795601487159729, 1.0.0-candidate, readiness 200; no held-out rerun. TypeScript no-emit passed; frontend tests/lint/build final results blocked by unsolicited telemetry auto-review, no bypass. 97 disposable DB tests collected, not executed (no credentials/safety gates); browser/network acceptance pending. See [M03_PLATFORM_INTEGRATION_ACCEPTANCE.md](M03_PLATFORM_INTEGRATION_ACCEPTANCE.md) for exact scope, owner commands and open checks. No M04–M06, unrelated platform, artifact, database, commit or push changes. R08 M03 implementation pending acceptance; R04/G3 and broader gates remain open. Preserve all six modules, F01–F27 and R00–R10. Next: guarded owner verification and browser D01–D07 before M03 signoff; keep subsequent ML integration separate.

Additional live socket evidence: agent-started Uvicorn PID 35172 on 127.0.0.1:8003 returned three readiness GET 200 and two adapter POST 200, confirmed in actual service logs (Grad-CAM off/on, exact Apple___Apple_scab, 0.795601487159729, 1.0.0-candidate); exited cleanly. This establishes standalone network/adapter parity, not authenticated gateway/browser acceptance. The final minor frontend stale knowledge-response guard was added after the successful TypeScript check; final frontend re-verification remains owner-side.

## Overnight integration design reconciliation — 28 December 2026 IST

M03 disease, M04 historical yield and M05 next-day measured moisture pages now have a farmer navigation path, field context, history and explicit status/limitations; M06 remains gated. Source inspection confirms the existing dark result heading contrast rules and independently scrollable sidebar remain intact. Current TypeScript passed with all new pages and seven new regression cases present; frontend unit/lint/production build execution and rendered real-account acceptance remain blocked. No visual acceptance, comprehensive premium redesign, responsive/keyboard/a11y certification or interaction-state audit is claimed. Keep all global and module-specific design requirements intact, including GIS, visitor/marketplace, admin, knowledge, mobile, dashboards, future M06 forecast horizon and distinction from observed prices. See OVERNIGHT_EXECUTION_REPORT.md for remaining checks.

## Final corrective design pass — 28 December 2026 IST

Disease classification and marker en-dash formatting retained; test expectations corrected. Effect-owned history cancellation eliminates stale responses across field/page/retry/refresh and Strict Mode, with five new lifecycle regression cases. Route-level lazy GIS, marketplace, intelligence and related pages retain authenticated and visitor shell with accessible loading status. No new design system, no chunk threshold increase. Owner database acceptance 99/99 twice, final frontend unit/lint/build and measured optimized chunk sizes pending (managed telemetry rejection). Consolidated M01–M05 browser workflow includes responsive, contrast, focus and navigation checks; no comprehensive UX acceptance claimed.

## Owner final frontend acceptance — 28 December 2026 IST

Owner final verification completed: **72/72 Vitest tests passed across 20/20 files in 14.79 seconds**; TypeScript passed; ESLint passed with **zero warnings**; production build passed in **2.40 seconds**. Main JS bundle reduced from 565.48 KB to 285.14 KB (49.57%); gzip from 170.90 KB to 89.67 KB (47.53%). Lazy-loaded route chunks generated successfully; prior oversized-chunk warning absent. Existing non-blocking jsdom canvas diagnostic remains; not an ESLint warning or failure. Both original M03 assertion failures and all five new asynchronous lifecycle tests passed in the full suite. Database acceptance remains complete: 99 passed twice (161.24s / 171.43s), zero failures/errors/skips, verified disposable identity, safety gates and credential cleanup. Current automated platform acceptance: 161 backend security passed with two explicit managed-Windows skips, 99 integration passed, 72 frontend passed (332 distinct passing platform cases, not counting repeat runs); owner current frontend and DB evidence, agent current security evidence. Do not repeat completed automated tests absent relevant changes. Final current frontend and database acceptance are complete, superseding earlier blocked/pending statements. Next exact task: execute guarded seven-terminal startup and ordered real-account M01–M05 browser workflow in [M01_M05_BROWSER_ACCEPTANCE.md](M01_M05_BROWSER_ACCEPTANCE.md); record actual per-case observations and upstream HTTP correlation only if seen. Overall platform acceptance remains open; no G1 current browser or G3 acceptance asserted; M06, live provider/source/corpus, UX and deployment dependencies retained. No application, ML, database or Git changes in this documentation-only update; no further optimization or unrelated work before browser acceptance.

## Living Terrain B01 weather finishing — 29 December 2026 IST

Owner confirmed actual selected Test Field, current conditions and complete seven-day Open-Meteo forecast with planning limitations, source licence and time provenance. A03 core local operational acceptance is complete. B01 weather-only presentation updates specify °C on current and forecast temperatures, strengthen foreground contrast using existing palette tokens, and replace the exact known provider/licence URL text with named links retaining transformation disclosure and timestamps. Solid token contrast calculations: ivory/forest 13.15:1, muted/paper 5.91:1, canopy/ivory 7.08:1, ink/paper 16.60:1; actual rendered visual contrast/responsive acceptance pending. Targeted Weather.test.tsx: 6/6 passed in 3.39s. No changes to provider or API behavior. Optional condition icons deferred. B01 final scope remains rendered responsive layout, keyboard/focus, sidebar scroll and form/table/action alignment across existing pages; do not reopen completed feature implementation. Full frontend regression, type/lint/build and remaining weather behavior stay in consolidated acceptance.
