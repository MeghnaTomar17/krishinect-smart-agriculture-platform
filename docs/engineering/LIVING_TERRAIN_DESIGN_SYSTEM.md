# Living Terrain — proposed Agricultural Intelligence Design System

**Status:** Phase 1 proposal, 28 December 2026 IST. Not approved or implemented. No production frontend, backend, model or data changes.

## Identity

Rooted in nature. Driven by intelligence. The recognizable visual device is a set of nested, slightly offset contour/furrow lines (a field viewed from above), not a generic leaf. Pair the mark with a strong, restrained wordmark. Geographic intelligence is the primary visual language; organic editorial typography and authentic photography establish an approachable brand; precise technical measurement styling is an accent, not the dominant aesthetic.

Three surface modes: (1) ivory editorial public/auth/commerce/knowledge; (2) warm workspace with structured contextual panels; (3) forest/ink instruments for charts and the map's control chrome. Map tiles remain provider-rendered. Functional states retain semantic meaning, not green by default.

## Proposed tokens

| Role | Value | Use |
|---|---|---|
| Forest | #142B23 | Shell, primary buttons, dark text |
| Canopy | #355744 | Secondary dark surfaces |
| Sprout | #B8D86B | Selected/active accents on forest; text only with dark ink |
| Ivory | #F3F0E5 | Main canvas |
| Earth | #B89570 | Neutral accent, illustration, dark text on earth |
| Ink | #101C16 | Body text and technical canvas |
| Stone | #E3E5DB | Borders, secondary surface |
| Muted | #52655B | Secondary normal text on ivory |
| Error | #A22B25 | Error text/indicator |
| Warning | #80530E | Warning text/indicator |
| Info | #315D81 | Informational text/indicator |
| Focus | #456348 | Focus outline on light surfaces; sprout on dark |

Calculated WCAG relative-luminance contrast for solid token pairs: ink/ivory 15.34:1; forest/sprout 9.34:1; ivory/forest 13.15:1; ivory/canopy 7.08:1; muted/ivory 5.46:1; error/ivory 6.33:1; warning/ivory 5.82:1; info/ivory 6.11:1; focus/ivory 5.88:1; forest/earth 5.41:1. Earth/ivory 2.43:1, so earth is not a foreground text or sole focus indicator on ivory. These are token calculations only, not WCAG certification or a rendered contrast audit. Use text/icon/status in addition to hue.

## Typography and geometry

Proposed Fraunces display serif + Manrope interface sans. Use system monospace for sparse coordinates/measurements, tabular numerals, max three families. Until font licensing and acquisition are reviewed, use Georgia and system sans fallback; no externally hosted font requests. Display 56–84px desktop public; 34–48px workspace display; 24–30px section titles; 15–17px body; 13–14px labels, ≥1.45 body leading. Fluid clamp for compact widths. Spacing scale 4/8/12/16/24/32/48/64/96. Modest 8–16px radii, mostly restrained borders instead of shadow stacks; large art crops can have deliberate square edges. Focus is visible and independent of hover.

## Navigation and composition

A dark compact category rail with visible labels (Overview, Land, Intelligence, Markets, Resources; role-specific categories), a contextual navigation strip/drawer, and a thin utility header for account, notifications and messages. Every existing destination remains discoverable through contextual navigation and direct URLs. At ≤800px use existing accessible drawer architecture, not an icon-only rail; keep focus trap, Escape, return focus, scroll lock, skip link and account logout. The mobile flow must not require hovering.

Desktop: split compositions, asymmetry, field map anchoring farmer home; near-full map with detail inspector; lab with upload and result side by side; market research chart-first; commerce editorial grid and filters; admin restrained dense tables. Responsive: constrain long form controls, use stacked detail panels and accessible expanding filters, map height based on screen rather than page width, horizontal scroll only inside explicit tables. Layout tokens are not a mandate to build identical cards.

## Existing component migration inventory

Reuse or style existing Button, Card, StatCard, FormField, States (Loading/ErrorNotice/EmptyState/Pager), ConfirmDialog, LocationFields, ListingCard, BuyerActions, FieldContextSelect, FieldRecords, PredictionList, IntelligenceHistory, NearbyMarkets, PriceChart, and MapContainer. Preserve public props and accessibility behavior. Establish semantic wrappers for page intro, contextual inspector, toolbar, data provenance/date, empty state and responsive content. Do not build a parallel component library. Move legacy styles incrementally; token-based styles with intentional page-specific classes, not global overrides. Motion only brief transitions and reduced-motion support.

## Scientific visualizations

PriceChart currently leaves missing intervals blank and renders labels, points, range and dates; preserve its semantics and accessible table. No fabricated history, trend, interpolation, sensor readings or nutrient targets. Use actual chart datasets, explicit units, observation date and provenance. M03 attention heatmap not disease location; M04 historical regional estimate only; M05 persistence next-day estimate only; M06 historical observed weekly medians as primary experience, optional research disclosure, no active forecast controls when unavailable. Operational mandi is separate.

**Approval needed:** choose the concept direction before Phase 2. Final font/asset decisions depend on license and local quality review; no production asset approved yet.


## 29 December 2026 IST - implemented refinement baseline

The approved Living Terrain design is now the existing product baseline, not a new proposal. Preserve the established application shell, colors, typography, real assets, lazy routes, and page-specific compositions. The release refinement adds canonical sidebar/breadcrumb context for nested routes, responsive two-column listing editing (single column on narrow screens), visible image-upload controls, shared factual market source/synchronization panels, and explicit confirmation for session revocation. Analytics activity has a readable daily-count table alternative and shows an empty state when there is no activity. No new component library, asset download, model changes, GIS redesign, or backend contract was introduced by this refinement.

Synchronization configuration, attempt, success, freshness, observation date and cooldown must be distinct. Display timestamps in IST; never imply an actual successful import from configured scheduling or a provider failure. Public refresh reads stored observations, not the external provider. Only authorized administrators can initiate an eligible sync with a reason. Nearby discovery uses verified market locations only; price coverage and location coverage are different. Existing manual CSV imports and historical M06 observations remain separate.

Rendered breakpoints, contrast, focus order, dialogs, real-source attribution and map interactions remain mandatory consolidated browser checks; these source changes alone do not establish visual acceptance.
