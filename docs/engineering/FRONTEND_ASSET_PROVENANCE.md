# Living Terrain — asset provenance proposal

**Phase 1 only.** No production photography, fonts, icons, map layers or files are acquired/installed by this proposal. Existing map and listing asset behavior stays intact.

| Asset | Proposed source/treatment | Status |
|---|---|---|
| Aerial farm hero + editorial agricultural visuals | Original generated illustration/photorealistic concept or separately authorized/licensed photos; record generation/source, author, license and usage | Concept only; production approval pending |
| Abstract furrow/contour mark | Original custom brand mark; simple locally rendered geometry/CSS or permitted image asset; never a copied logo | Proposal |
| Fraunces, Manrope | Candidate fonts; verify exact retrieved license files and version before local WOFF2 use, retain notices; fallback Georgia/system sans | Not downloaded, exact licensing not independently verified this turn |
| Technical numerals | System monospace/tabular numeric settings | Proposal |
| Icons | Existing local icon paths and map marker assets; retain provenance, avoid dependency expansion | Existing |
| OSM tiles/Leaflet | Existing map provider and attribution unchanged; no new satellite or imagery layer | Existing |
| Plant lab previews | Actual uploaded plant photo/model-produced Grad-CAM only in production; descriptive alt; conceptual plant images are illustrative | Concept only |
| Marketplace photos | Actual seller-provided image_url with category-labeled missing-image fallback; no generic photo presented as a seller listing | Existing |
| Chart and field imagery | Real observed values and owned saved geometry only; design mockups may depict explicitly labeled illustrative data | Concept only |

For every approved production asset record local relative path, source URL or generation record, creator, exact license/rights, attribution requirements, file SHA-256, bytes and purpose; inspect responsive crop and alt text. Optimize to WebP/AVIF where appropriate, lazy-load noncritical imagery, use responsive dimensions and locally served fonts. Do not hotlink random images or imply endorsement, customer identity, real farm locations or operational observations. Generated concept art is a design proposal rather than an operational data asset, and its UI text/details require review; no generated chart values or listing content will be migrated.

Asset acceptance remains pending owner review. Public/commercial data rights remain separate from visual asset licensing.


## Concept review notes (generated design boards)

Three paired visual boards have been generated in the conversation: landing/farmer home; GIS/plant laboratory; historical market intelligence/marketplace. These are static design renders, not screenshots or functional prototypes. The strongest transferable ideas are terraced-farmland photography, contour/furrow mark, editorial display type, warm ivory canvas, map-dominant workspace and chart-first market research.

Important corrections before implementation: the illustrative aerial imagery in GIS/home is not a licensed live basemap; retain actual existing OSM tile provider and attribution. The GIS mockup's delete, place search and other illustrative controls are not approved new capabilities; preserve actual archive/draw/edit only. M03 render mentions HEIC and sample file limits/analysis guidance that are not a contract; use existing accepted formats, validation and model-produced output only. M06 sample chart uses a Haryana market/date not verified by the actual 50-series history; actual API-supported Maharashtra series, cutoff, unit and gap-aware chart must replace all sample labels/curves. Buyer mockup top navigation and saved searches/alerts sample may show unimplemented or unauthorized destinations; use role-specific existing routes only. No illustrative listing images, invented seller records, numeric measures, field locations or real-world claims are to be shipped. Wordmark/rail variation between boards is conceptual; select one consistent mark and rail on approval.

The generated images were delivered inline in this conversation and not installed into the repository, and are not production-approved assets. The concept board is not a substitute for the later before/after screenshots or browser acceptance.

## Implemented local brand and landing assets - 29 December 2026 IST

- Original brand SVG and local raster derivations: exact assets and SHA-256 inventory in BRAND_IDENTITY.md. No third-party artwork dependency. Existing illustrative generated landscape `frontend/public/living-terrain-hero.jpg`, SHA-256 `7926509be9183226bbbfdefd0533fce2d1e14f49ea8df0891285e9eb48d813c8`, retained.
- Original CSS/HTML field schematic, intelligence flow and journey illustrations in Landing.tsx/Landing.css. Not screenshots; no coordinates, synthetic user/listing records or external imagery. Generated farmer/buyer photo transfer was rejected by managed security (unsolicited Visual Studio telemetry); not installed. Original interface-style illustrations used instead.
- `frontend/public/landing/gradcam-validation.png` (215,457 bytes; SHA-256 `23318d488019cc484db309d556d7e19b4bc20f2e5633195e9660d1f48b6c6eaf`) is a byte-identical copy of `ml-services/disease-detection/experiments/cnn_v1/runs/continuation_from_run_20261216_153918/plots/gradcam_validation.png`. PlantVillage original dataset, pinned release as documented in module README and `data/metadata/plantvillage_attribution.md`, CC BY-SA 3.0. Full figure retains correct and incorrect classifications; local lazy-loaded research illustration only. Private local portfolio candidate under existing owner research approval; verify display/redistribution and attribution/share-alike obligations before staging this asset for public distribution or building/hosting publicly. No model artifact, dataset or experiment modified. No diagnostic-proof claim.
- Dated market examples from read-only development reconciliation (Haryana, 28 Dec 2026): Beri APMC Paddy (Basmati) 5,600; Gohana APMC Apple 8,000 and Banana 2,200, INR/quintal, original AGMARKNET/data.gov.in, GODL-India. Verified scope: 16,200 official observations, 27 states/UTs, 271 distinct commodity IDs. Static dated coverage; no automatic synchronization or live-rate claim.

Public release rights, complete approved privacy policy and final absolute Open Graph URL remain separately gated.


Static local verification passed: required assets and references exist; Grad-CAM file matches the original SHA-256 exactly; no unexpected control characters/trailing whitespace in reviewed new landing/brand source and docs; CSS braces balanced. No obsolete TerrainBrand references remain. These are not frontend build or rendered assertions. The interrupted original photo transfer left a partial 1,200,000-byte file at D:\workspace\krishinect-landing-contact-sheet-20261229.png (outside repository); it is not a usable or staged asset, and was not retried.

Release safeguard update: the byte-identical Grad-CAM figure has been relocated from frontend/public/landing/gradcam-validation.png to frontend/private-preview/gradcam-validation.png (Git-ignored, outside Vite's public asset directory and explicitly excluded by Dockerfile.production.dockerignore). The original experiment figure remains unchanged; both SHA-256 values still match 23318d488019cc484db309d556d7e19b4bc20f2e5633195e9660d1f48b6c6eaf. Local development can display the optional private preview; public builds display a truthful model-attention explanation with attribution, and a missing image also falls back. This supersedes the earlier public-path entry; do not add the preview to Git or production images. Underlying model/dataset rights gates remain.
