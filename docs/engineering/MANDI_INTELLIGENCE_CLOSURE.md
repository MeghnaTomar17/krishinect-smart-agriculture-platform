# Mandi Intelligence closure verification — 28 December 2026

## Decision

**Release readiness is not established.** The supplied AGMARKNET execution completed successfully, and local input, backend security, frontend test, lint and build checks pass. Database-backed verification of the three pilot market geometries, their associated observations, and the live nearby-market API/UI remains blocked because PostgreSQL and the API are not running. Both supplied CSV files were available and inspected.

## Import evidence and freshness

Owner-supplied command output for run `133ce4c8-589b-4ced-b6b8-ae549f20b26f` reports source checksum `b05d6f60e0e8013f6d9152327c8353c9a1811651cdceb68a97f2706fec8dcf4c`, 0 inserted, 0 updated, 16,200 unchanged, 0 rejected, latest observation `2026-12-28`, and 0 commodities added in this run. The owner also reports 265 commodities were added in the earlier expansion. These are execution results supplied by the owner; direct database readback of the run row and market records was unavailable.

An independent local normalization pass over the supplied CSVs attached locations to 20 price rows spanning exactly three market keys. It matched Beri APMC at (28.69052, 76.57487) with 1 observation, Gohana APMC at (29.14740, 76.68469) with 17 observations, and Mumbai-Onion & Potato Market at (19.07262, 73.00630) with 2 observations; all 20 source rows are dated 2026-12-28. This proves that the provided crosswalk joins the source export, not that the points or prices persisted. The importer fills a market location only when the existing market has no `location_source`; database readback is still required.

The development database target in `backend/.env` resolves to `localhost:5432`; no listener was present. The isolated test port `127.0.0.1:55433` and API port `127.0.0.1:8000` were also closed. Docker is installed but its engine is stopped. No database or application process was started, and no existing database was modified.

AGMARKNET observations are official daily reported market prices, not live quotes or forecasts. The sync code labels the source `agmarknet-ogd`, records `Government Open Data License - India (DMI / AGMARKNET)`, preserves the source reference, and requires an explicit price unit. This run used `quintal`. Freshness reported by the run is current through 28 December 2026; this is not independently confirmed from the database or API in this verification.

## Coverage and GIS limits

The supplied input contains 16,200 rows, 1,722 distinct market names, and source coordinates for 3 distinct markets (20 rows). The latest import reports 265 commodities added during its earlier expansion. Actual database totals and persisted-coordinate coverage remain unknown. No nationwide coordinate coverage is claimed. Automated synchronization remains deferred.

Nearby discovery is implemented by `GET /api/v1/mandi/markets/nearby`: it filters to markets with stored locations, applies a bounded radius, computes PostGIS geography distance, and returns sourced location metadata and recent observations. Distances are straight-line distances, not road routes. Markets without independently sourced coordinates cannot appear, and the route has not been exercised against the current persisted pilot locations in this session.

## Checks completed

- Backend Mandi/GIS security regressions: **19 passed** (`test_platform_stabilization.py`, `test_gis_validation.py`).
- AGMARKNET preparation and input-validation regressions: **8 passed** (`test_agmarknet_preparation.py`).
- Frontend Mandi price page regression tests: **2 passed**. These cover stale response suppression and retry/error state; the nearby component is mocked in this suite.
- Frontend TypeScript production build: **passed**.

## Checks outstanding

- Read the named import run and target market rows from the authorized disposable PostGIS database; verify each geometry, `location_source`, market identity, linked price count, source/unit, and newest observation.
- Exercise price/history/source and nearby endpoints against those persisted rows, including a radius query that returns the expected market and the relevant associated observations.
- Run the database-backed `backend/tests/test_mandi.py` and `backend/tests/test_mandi_import.py` suite against the authorized disposable database, then verify nearby results in the rendered frontend with actual API responses.

No database mutation, unrelated module edit, push, or release-ready declaration was made during this verification.
