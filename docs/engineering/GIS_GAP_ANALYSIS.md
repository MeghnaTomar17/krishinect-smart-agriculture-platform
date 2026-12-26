# GIS and farm management gap analysis

**Snapshot:** 2026-11-14 · **Status:** GIS remains partially implemented. No migration or live database operation was performed for this milestone.

## Existing implementation and evidence

| Capability | State | Detail |
|---|---|---|
| Farm persistence | Implemented, schema-level | `farm_locations` has UUID, farmer FK, name, `GEOMETRY(Geometry,4326)`, optional hectares, and created timestamp. A farmer can own many farms. There is an FK index and a GiST index named `idx_farm_locations_geometry`. |
| GeoJSON and conversion | Partial, strengthened this milestone | GeoAlchemy2 converts WKB/WKT geometry; Shapely validates/serializes. API accepts 2D WGS84 Point, Polygon, MultiPolygon only, with bounds, ring closure, vertex limit, and topology validation. Legacy stored rows were not scanned. |
| CRUD and ownership | Partial | Farmer-only create/list/update/delete existed, with owner filter on update/delete and list. Added owner-filtered detail, paginated list, bounded spatial queries, and atomic bounded import. DB-backed authorization and CRUD have not been run. |
| Farm area | Partial | Boundary area is computed with PostGIS `ST_Area(geography)` and divided by 10,000 to hectares. Point records may retain optional manually entered area. Runtime/PostGIS result remains unverified. |
| Spatial query | Partial | Owner-scoped intersection uses `ST_Intersects` and the existing GiST index; nearby uses an indexable geometry bounding prefilter plus exact geography distance. Requests are bounded to 100 results and 50 km. No performance plan/profile has been captured. |
| Frontend | Partial | Existing React Leaflet/OpenStreetMap remains. Farm page now has paged selection, point and polygon layers, point placement, polygon drawing/replacement, area display, import/export, layer toggles, validation/error states, and responsive styling. Map rendering is not browser-verified because the local preview is unreachable in the managed runtime. |
| Farm management records | Missing | No farm-linked crop cycle/variety, season, sowing/harvest, activity-history, soil observation, or farm profile entity exists. Crop listings belong to a farmer, not a farm. No such data is fabricated. |

## Spatial contract

- Input/output GeoJSON coordinate order is `[longitude, latitude]`; the API persists SRID 4326 (WGS84), two-dimensional coordinates only. No implicit CRS transformation is performed.
- Accepted geometry types are Point, Polygon and MultiPolygon. Geometry collections, lines, Z/M coordinates, empty or malformed sequences, unclosed polygon rings, self-intersecting/invalid polygons, and more than 10,000 positions are rejected.
- Polygon and multipolygon area is boundary surface area using the PostGIS spheroidal `geography` calculation, represented in hectares. A point has no calculable parcel boundary; its optional area remains an unverified/manual figure.
- Spatial rectangle search requires west < east and south < north. Antimeridian-crossing boxes are not supported. Nearby radius is greater than zero and at most 50,000 meters. Both query result limits are at most 100.
- `GET /api/v1/maps/farms` remains for compatibility. The frontend uses `/farms/page` (20 records by default, max 100). The compatibility route still returns all owner farms and should be retired only after client compatibility is established.
- `GET /farms` is a GeoJSON export. `POST /farms/import` accepts a FeatureCollection of 1–100 farms and writes it in one transaction; each feature needs a nonempty `properties.name`.

## Farm management design proposal (no migration created)

The detailed schema and service-boundary review is in [FARM_HISTORY_SCHEMA_REVIEW.md](FARM_HISTORY_SCHEMA_REVIEW.md). In brief, keep `farm_locations` as the spatial aggregate; add crop cycles and activities as farm-scoped history; model soil as sourced samples with typed measurements after units and correction rules are selected. Do not backfill from listings or recommendations; existing records do not establish that a crop was grown at a given farm. Farm deletion/retention and history correction policies block implementation.

## Unverified and manual decisions

- No disposable PostGIS target is configured, so farm route authorization, area SQL, import rollback, query results, GiST plan usage, and migrations were not exercised against PostGIS.
- Existing DELETE physically removes a farm. A soft-delete/audit/history policy and the meaning of deleting an active farm remain owner decisions; the pre-existing endpoint was preserved.
- Polygon draw/replacement UI creates one polygon without interior holes. API validation/import supports polygon holes and multipolygons. Drawing holes, editing individual vertices, snapping, geometry simplification, map tile availability, and mobile touch behavior need rendered QA.
- No soil data, crop-cycle/activity history, farm-specific listing linkage, spatial recommendations, marketplace distance filter, or environmental overlay exists.
- The external OpenStreetMap raster tile service needs connectivity and attribution; no key is currently required by the implementation.

## Verification

Database-free geometry validation and PostGIS SQL-expression/ownership-shape contract tests are in `backend/security_tests/test_gis_validation.py`. They validate WGS84 bounds/order, supported types, closure, invalid geometry rejection, SRID, owner predicates, result caps, and geography/hectare conversion expression. These do not replace a real PostGIS test. Backend integration tests remain behind the disposable database gate.

On 2026-11-14, `python -m pytest -q security_tests` reported 66 passed and 2 skipped; the two skips are the documented Windows async-runtime cases. `python -m pytest -q -rs tests` reported 32 skipped because no `TEST_DATABASE_URL`, `APP_ENV`, mutation opt-in, or disposable acknowledgement was present; the ordinary local `.env` has a `DATABASE_URL` key but it is not used as fallback. No database connection was attempted. The GIS-focused tests are included in the 66 database-free passes; no PostGIS integration, migration, rendering, query-plan, or live map interaction was verified.

Frontend regression checks on the same date: Vitest 7 files / 20 passed, ESLint passed with zero warnings, and `npm run build` passed (`tsc -b` plus Vite 6.4.6 production build). `npm ls --depth=0` reported no dependency errors. These source/test/build checks do not constitute rendered browser review. The earlier preview investigation found Vite ready on loopback while the managed browser could not connect; rendered desktop/tablet/mobile QA therefore remains unverified. Axe is used in component tests for selected views (color contrast excluded); that is not a complete accessibility audit.
