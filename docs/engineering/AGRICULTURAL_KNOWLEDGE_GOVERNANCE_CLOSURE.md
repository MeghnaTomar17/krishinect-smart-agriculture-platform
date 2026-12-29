# Agricultural Knowledge Hub and Governance — implementation and closure

## Decision and current state

The Knowledge Hub and governance implementation is complete in the working tree, but **release readiness is not established**. The additive database migration and starter-corpus import have not been applied because the configured local Postgres service is unavailable and no authorized disposable database credentials are configured in this session. There is no verified count of documents currently stored in the database. The reviewed local manifest has 15 records, including 7 nationwide scheme references; those are catalogue candidates, not evidence of live database publication.

The browser-level workflow against a running API and database was not available. Automated frontend tests exercise the catalogue with mocked API responses.

## Audit findings

- Migration `011_governance_knowledge` already defines audited moderation, admin audit, knowledge-document and knowledge-chunk tables. Knowledge documents have stable unique source keys; chunks cascade on document deletion and have a PostgreSQL full-text GIN index.
- Existing ingestion replaces content for the same source key and does not duplicate chunks when content is unchanged. Admin create/replace and removal routes require an administrator; source writes require a reason and explicit permission/accuracy confirmation and create audit events.
- Search uses PostgreSQL English full-text ranking, returns at most five excerpts with source metadata, and reports insufficient evidence when there are no matches. It is cited lexical search, not semantic search, RAG or generated agricultural advice.
- Before this work there was no category field, no recorded source verification date, and no public browse or resource-detail API. The local starter manifest was not automatically loaded. There was no government scheme catalogue.
- There is no draft/publish status. An administrator-approved indexed resource is visible to authenticated users through search and catalogue APIs.

## Implemented changes

- Added migration `013_knowledge_catalogue` for a required category (default `general`) and nullable historical `verified_on` date, plus a category index. Existing records are preserved. New admin writes require a source verification date.
- Added authenticated paginated resource browsing, category filtering, stable-key detail reads, and category-filtered cited search. Source key, publisher, category, scope, URL, licence/attribution, publication date and verification date are returned where recorded.
- Added category and verification-date fields to admin source management, source detail pages, category navigation, source links, and scheme-specific eligibility/window caveats. Existing audited admin upsert/remove flow is reused.
- Added an idempotently importable, concise source manifest at `backend/knowledge/starter_corpus.json`. It is validated without database writes by `python -m app.services.knowledge_bundle --file knowledge/starter_corpus.json`; adding `--approve` writes to the configured database and should only be used with the explicitly intended database.
- Added API, schema, bundle and frontend regressions. Added a database integration case covering admin permission, idempotent upsert, browse, category filter, resource detail, cited search, removal and post-removal 404.

## Manifest statistics and coverage

These are exact counts in the local reviewed manifest, not live database counts:

| Category | Resources |
| --- | ---: |
| Government schemes | 7 |
| Crop practices and local KVK guidance | 1 |
| Soil nutrients | 1 |
| Sustainable practices and crop rotation | 1 |
| Pest management | 1 |
| Plant health and disease references | 2 |
| Water management | 1 |
| Post-harvest | 1 |
| **Total** | **15** |

All 15 records have a source publisher, source URL, attribution statement and `verified_on` date of 2026-12-28. Eight are agricultural guidance summaries and seven are scheme references. Nationwide scheme references are PM-KISAN, PMFBY, KCC, Soil Health Card, PMKSY, AIF and e-NAM. No state-specific catalogue is included.

The summaries are original short descriptions and direct farmers to the official authority. Guidance is qualified by crop, state, season, soil and local conditions. No pesticide rate, guaranteed outcome, universal eligibility or undocumented benefit is added. PMKSY and AIF explicitly say that a current farmer-facing application window was not confirmed. The linked AIF guidelines describe the original loan-disbursement period ending in FY 2025–26; the catalogue does not claim a later extension. e-NAM is identified as a trading platform, not a subsidy or guaranteed price.

## Sources and attribution

Official Indian government and ICAR sources used in the manifest:

- [PM-KISAN](https://pmkisan.gov.in/) — current portal, registration/status and scheme information.
- [PMFBY FAQ and portal](https://pmfby.gov.in/faq) — crop insurance purpose and notification-dependent coverage; crop, area and season terms remain local.
- [Kisan Credit Card, Department of Financial Services](https://www.financialservices.gov.in/agriculture-credit) — credit purpose and listed applicant groups; bank assessment and current lending instructions control.
- [Soil Health Card portal](https://soilhealth.dac.gov.in/) and its [official FAQ](https://soilhealth.dac.gov.in/files/FAQ_Final_English.pdf) — tested soil status and related nutrient/advisory service.
- [PMKSY official FAQ](https://pmksy.gov.in/pdfLinks/FAQ.pdf) — irrigation access and water-use objectives; current component and application availability are not asserted.
- [Agriculture Infrastructure Fund official guidelines](https://agriinfra.dac.gov.in/Content/DocAttachment/FINALSchemeGuidelinesAIF.pdf) — eligible financing purpose, entity types and the historical implementation window.
- [e-NAM](https://enam.gov.in/) — participating-market electronic trading and price discovery.
- [ICAR KVK network](https://icar.org.in/en/krishi-vigyan-kendras-kvks) — district-level demonstrations, farmer training and advisories.
- [ICAR Kharif agro-advisory](https://icar.org.in/sites/default/files/2022-09/Kharif-agro-advisory-2022.pdf) — dated post-harvest reference; current crop-specific moisture/treatment instructions must be checked separately.
- [FAO integrated plant nutrient management](https://www.fao.org/agriculture/crops/core-themes/theme/spi/scpi-home/managing-ecosystems/integrated-plant-nutrient-management/en/), [conservation agriculture and crop rotation](https://www.fao.org/conservation-agriculture/in-practice/species-diversification/en/), and [integrated pest management](https://www.fao.org/pest-and-pesticide-management/integrated-pest-management/en/) — global principles labeled as non-India-specific references.
- [University of Minnesota Extension early blight](https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/early-blight-in-tomato-and-potato) and [late blight](https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/late-blight) — explicitly labeled Minnesota references, not India treatment guidance.

Source pages were checked on 2026-12-28. Official scheme pages and state notifications remain the controlling source for changes after that date. The application has no automated source synchronization.

## Database and API

Migration chain inspection reports a single Alembic head, `013_knowledge_catalogue`; the migration has not been run against a database. API route registration/OpenAPI inspection passed for:

- `GET /api/v1/knowledge/resources` — authenticated browse, pagination and optional category filter.
- `GET /api/v1/knowledge/resources/{source_key}` — authenticated resource detail.
- `GET /api/v1/knowledge/search` — authenticated cited full-text search; optional crop and category filters.
- Admin knowledge list, upsert and remove — administrator-only, with reason and audit event.

The manifest validator reports 15 records without writing to a database. Live persistence, migration execution, search result relevance on Postgres, API authorization against a real database, and repeat import against stored records remain unverified.

## Verification results

- Bundle/catalogue backend security suite: **208 passed, 2 skipped** after updating a prior assertion that expected 5 manifest records; it now checks 15 records and 7 scheme entries.
- New backend catalogue cases: **4 passed**.
- Knowledge Hub UI tests: **2 passed**.
- Frontend admin data-management and Knowledge Hub tests: **4 passed** (2 files).
- Full frontend unit suite: **111 passed** (30 files).
- Frontend production build: **passed** after the catalogue work.
- Frontend lint: **passed** with zero warnings.
- OpenAPI route registration and single Alembic head: passed.
- Database integration tests and real browser acceptance: blocked by unavailable local Postgres/API and absent authorized disposable DB configuration.

The final full frontend run passed 111/111. No authentication changes were made.

## Manual update and acceptance procedure

1. Review source accuracy, permission, application status, state scope and verification date for a proposed resource. Update the stable-key record in `backend/knowledge/starter_corpus.json` or use the admin Knowledge form. Keep summaries concise and link the controlling official source.
2. For a database import, configure `DATABASE_URL` to the specifically authorized target, apply `python -m alembic upgrade head`, then run `python -m app.services.knowledge_bundle --file knowledge/starter_corpus.json --approve`. Do not point this command at a development or production database for acceptance testing.
3. Against the authorized disposable Postgres/PostGIS database, run the guarded test setup described in `docs/engineering/DISPOSABLE_POSTGIS_TEST_SETUP.md`, then run the governance integration tests. Verify stored document count, 7 scheme entries, metadata, repeat-import idempotency, user/admin access, source citations and removal behavior.
4. Start the app against that same approved test target and exercise `/knowledge`, a scheme detail, category filter, external official link, empty/error state, and admin create/update/remove. Confirm the UI does not claim an eligibility decision or unverified application window.

## Limitations and deferred work

- The local manifest is curated but has not been loaded into the target database; current database counts and operational corpus coverage are unknown.
- Verification is a dated manual review; no crawler or synchronization exists. AIF and PMKSY current application windows need authoritative re-check before any claim of availability.
- Crop guidance is concise and partial. KVK/local extension remains necessary for crop-, district-, season- and soil-specific advice.
- No semantic retrieval, generated answer, scheme eligibility checker, submission flow, multilingual corpus or exhaustive state scheme catalogue is included.
- Accessibility and responsive behavior have unit-level/source-level checks only; no real browser screen-reader, mobile or role-specific acceptance was completed here.
