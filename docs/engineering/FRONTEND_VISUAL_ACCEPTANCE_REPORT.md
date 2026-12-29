# Frontend Visual Acceptance — Living Terrain (proposal checkpoint)

Date: 28 December 2026 IST. Phase 0 source audit complete; Phase 1 visual direction proposed, pending owner approval. No production redesign, build, broad testing or authenticated browser acceptance in this checkpoint.

## Baseline

Actual source audit covered React Router (33 path entries), auth/dashboard layouts, token + legacy CSS, farmer dashboard, GIS interaction component, M06 historical/forecast availability, marketplace cards and filtering, knowledge and shared states. Earlier product audit reports passing build/lint and 98 tests; these are historical and no claim of current full acceptance. Existing evidence folder has no screenshot files returned by inventory. No before/after screenshot or responsive browser pass claimed. Concept boards are design renders, not real application screenshots.

## Acceptance matrix (to execute after owner approves and implementation is complete)

| Gate | Evidence to collect | Status |
|---|---|---|
| Independent recognizable identity | Six actual redesigned pages and prior baseline capture; review typography, layout, asset consistency | Pending |
| Roles/deep links/auth | Anonymous listing, farmer/buyer/admin routes, session reload, email/recovery flows, unauthorized roles, navigation and logout | Pending |
| GIS | Actual saved field geometry, coordinate order, revision rejection, edit/drag, geotagged disease popups, bounds and attribution | Pending |
| Intelligence | Supported real M01–M05 inputs, outputs/units/limitations; M06 history and unavailable safeguards | Pending |
| Commerce/admin/data | Unit-aware filters, listing lifecycle, favorites/inquiries/messages, actual provenance, moderation, knowledge sources | Pending |
| States | Loading/empty/error/retry/success, stale weather/mandi, blocked providers, missing image/data and no fabricated values | Pending |
| Responsive | 360/390/768/1024/1440/1920 px, scroll width, map controls, table scrolling, drawer, touch target and browser zoom | Pending |
| Accessibility | Token pair calculation recorded; rendered contrast, axe, keyboard/focus/escape/return, semantic headings, labels, status, dialog trapping, chart alternatives and reduced motion | Pending |
| Engineering | TypeScript, lint zero warnings, production build, full current frontend tests and targeted regressions; compare chunk size against actual baseline | Pending |

Final screenshot protocol: capture exact pre-redesign working-tree version before changing it, with owner-authorized representative fixtures and same viewport/page context; after screenshots at the above widths. Avoid recording sensitive account info, tokens or real personal field locations. Record actual screen URL, viewport, fixture context, checks, limitations. No automatic acceptance for generated concept renders.

Changed files at this checkpoint: only four engineering proposal documents (LIVING_TERRAIN_DESIGN_SYSTEM.md, FRONTEND_TRANSFORMATION_PLAN.md, FRONTEND_VISUAL_ACCEPTANCE_REPORT.md, FRONTEND_ASSET_PROVENANCE.md). Any subsequent phase requires approval. No commits/push.


## 29 December 2026 IST - final refinement source review

Routes reviewed against the existing declaration inventory: 33 named paths plus the not-found fallback. This is a source/automated-test review, not a browser run.

| Area | Routes / source-level closure | Rendered status |
|---|---|---|
| Public | `/`, `/marketplace`, `/marketplace/:id`, fallback; evidence-based platform positioning, real actions and public marketplace preserved. No fabricated privacy/legal content. | Pending; approved privacy policy content/link required before public release. |
| Auth | `/login`, `/register`, `/forgot-password`, `/reset-password`, `/check-email`, `/verify-email`, `/google-auth`; simple existing forms, recovery only after generic credential rejection, no account enumeration; existing Google availability contract preserved. | Pending real mailbox/OAuth/keyboard; no provider calls here. |
| Farmer / GIS | `/farmer`, `/farms`, `/fields/:fieldId`, `/maps`; preserve current map-centric composition, field records and workflows; nested active navigation corrected. Area audit: geography ST_Area yields m2, service/analytics use m2 / 10,000 for ha, frontend converts ha/acres; no stored area modified. | Pending actual saved polygon versus dashboard, area provenance and narrow-screen map interaction. |
| Intelligence | `/crop-recommendation`, `/fertilizer-recommendation`, `/disease-detection`, `/yield-prediction`, `/irrigation-intelligence`, `/price-forecasting`; existing field context, result units, limitations and historical-only M06 scope preserved. | Pending supported inputs, results, failures and history. No M06 V3 work. |
| Weather | `/weather`; existing explicit provider, stale labels, location, temperature and date implementation preserved. | Pending real location and stale-data browser cases. |
| Mandi | `/mandi`; shared API status, IST timestamps, filter coverage and matching count from API, read-only Refresh records, scope explanation, unit-specific history, limited verified nearby locations; admin sync uses backend can_attempt and audited reason. | Pending actual source and cooldown/failure, no new import; owner provider quota issue remains separate. |
| Marketplace | `/marketplace/mine`, `/marketplace/create`, `/marketplace/:id/edit`, `/buyer`; current role controls and listing data preserved; responsive listing form, breadcrumb, image upload feedback, duplicate action guard. | Pending actual create/edit, image/consent feedback, buyer journey. |
| Communication | `/inquiries`, `/messages`, `/notifications`; existing inquiry/notification behavior preserved, message request participant guard, loading and empty state, accessible thread selection and compose. | Pending real conversation and mobile transitions. |
| Knowledge | `/knowledge`, `/knowledge/:sourceKey`; existing curated source catalogue and attribution preserved; canonical parent navigation. | Pending source/detail links, loading/error and responsive filters. |
| Profile / analytics / admin | `/profile`, `/analytics`, `/admin`; confirm session revoke/sign-out-all, distinguish failed session load from empty; chart alternative, true empty activity; admin sync state and counts plus existing audit route/tab. | Pending role security, focus and actual record checks. |

No screenshots or browser acceptance produced during this implementation. Keep the one consolidated acceptance session as the release gate. No DB mutation, new external probe, import, deployment, git commit or push performed by this refinement. Source-level verified limitations: current sync contract reports latest state/attempt/success/cooldown, and configured schedule; manual CSV import separately returns immediate import counts. The sync contract does not supply a durable sync-specific count/history series or verified-coordinate market total in public status. Do not invent those; use existing admin Audit and source status. Manual CSV fallback remains available.

### Automated evidence - final frontend run, 29 December 2026 IST

- Initial focused run: 6 files, 44 passed. Initial full run: 32 files, 150 passed. Final regression coverage includes nested navigation, contextual auth recovery, session confirmation/cancellation, failed session loading/retry, participant isolation, and mandi stored-record refresh/coverage.
- Final `npm.cmd run lint`: passed with zero ESLint warnings/errors (`--max-warnings 0`).
- Final `npm.cmd run build`: TypeScript project build and Vite production build passed; 217 modules transformed; main JS 309.13 kB / 96.18 kB gzip, main CSS 98.76 kB / 19.91 kB gzip, map JS 164.62 kB / 52.04 kB gzip. Lazy route chunks retained. No comparable pre-refinement immutable build baseline was captured, so no performance-improvement claim.
- Final `npm.cmd test -- --reporter=dot --maxWorkers=4`: 32/32 files, 154/154 tests passed, no failing or skipped tests reported. React Router v7 future-flag notices and jsdom canvas implementation message appeared in frontend testing; these are not lint failures or rendered acceptance evidence.
- Scoped tracked frontend `git diff --check`: passed (Git reported normal LF-to-CRLF conversion warning for AccountSecurity.tsx). No commit/push/deploy; all evidence is from the shared working tree, not a frozen revision.
