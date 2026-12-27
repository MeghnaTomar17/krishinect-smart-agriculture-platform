# R02.1 contract review: fields, farm history and prediction records

**Date:** 27 December 2026\
**Branch:** `claude/r02-platform-development` (from `8102cef`)\
**Status:** Proposed. Waiting for owner approval. No model, migration, API or UI change has been made.

## 1. What exists today

| Area | Current state |
|---|---|
| Migration head | `004_auth_lifecycle` (single head: 001 → 002 → 003 → 004) |
| Parcel table | `farm_locations`: `id`, `farmer_id` (cascade), `name`, `geometry` (generic `GEOMETRY`, SRID 4326), `area_hectares`, `created_at` |
| Indexes | `idx_farm_locations_geometry` (GiST), `ix_farm_locations_farmer_id` |
| API | Nine farmer-only operations under `/api/v1/maps/farms` |
| Area | `ST_Area(geography) / 10000` for polygons; manual estimate for points |
| Validation | 2D WGS84, finite, closed rings, Shapely-valid, at most 10,000 positions |
| Delete | **Hard delete.** Nothing is retained |
| Edit | Geometry is overwritten. No revision, no concurrency check |
| History | No crop cycle, soil, activity or prediction tables. M01/M02 results are not saved |
| UI | `/maps` places points and draws polygons. No vertex editing |
| Consumers of the parcel table | `gis_service`, weather farm route, `analytics_service` |

Each existing row is one parcel or one point. In the product model that is a **field**, even though the current code calls it a farm.

## 2. Decisions that need your approval

| # | Recommendation | Alternative and why not |
|---|---|---|
| D1 | `farm_locations` rows are **fields**. The table and ORM class keep their names. A new `farms` table is an optional grouping parent (`farm_id` nullable). **No backfill of farms.** | Creating one farm per existing row invents records the farmer never made. Making rows "farms" and adding a `fields` table would move existing boundaries to the wrong level. |
| D2 | **Archive instead of delete.** `DELETE /maps/farms/{id}` still returns 204 but archives. Archived fields leave lists, map, search, weather and analytics; history stays; restore is possible. No app path hard-deletes a field. | Keeping hard delete destroys history once child records exist. |
| D3 | Every geometry save creates a numbered revision. New `PATCH` requires the current revision (409 if stale). Legacy `PUT` stays without that requirement. | Overwrite loses the former boundary. |
| D4 | Soil observations and activities are **append-only**: a correction voids the record (with reason) and adds a new one. Crop cycles are editable. | In-place editing hides what was originally recorded. |
| D5 | Prediction history is written **by the server** when a prediction succeeds. There is no client "create record" endpoint. Model request and response bodies do not change. | A client-posted result can be forged, and model DTOs use `extra="forbid"`. |
| D6 | Who connects the recorder to the existing M01/M02 routes? Recommended: this platform track (query parameters, one service call, one response header). | If that counts as model-specific integration, I deliver the service and read API and leave the hook to the ML track. |
| D7 | Crop cycles store a required free-text `crop_name` and an optional `crop_category_id`. | The seed list has six categories, too few to require one. |

## 3. Schema (additive)

All ids are UUID, all timestamps are `timestamptz`.

### `farms` (new)
`id`, `farmer_id` → `farmers` cascade, `name` varchar(255) not null, `locality` varchar(255), `location` geometry(Point, 4326), `archived_at`, `created_at`, `updated_at`. Unique `(id, farmer_id)`.

### `farm_locations` (new columns only)

| Column | Rule |
|---|---|
| `farm_id` | nullable; composite FK `(farm_id, farmer_id)` → `farms(id, farmer_id)`, so the database rejects another farmer's farm |
| `area_sq_m` | double, null for points; canonical area, server-computed, check ≥ 0 |
| `revision` | int, not null, default 1 |
| `archived_at` | nullable |
| `updated_at` | not null; backfilled from `created_at` |
| `notes` | text, nullable |

`area_hectares` stays. For polygons it equals `area_sq_m / 10000`. For points it remains the farmer's manual estimate. The API labels this as `area_source`: `boundary`, `manual` or null. A partial index `(farmer_id) WHERE archived_at IS NULL` is added.

### `field_geometry_revisions` (new)
`id`, `field_id` → `farm_locations` cascade, `revision`, `geometry`, `area_sq_m`, `created_by_user_id`, `created_at`. Unique `(field_id, revision)`.

### `field_crop_cycles` (new)
`id`, `field_id`, `crop_name` varchar(128), `crop_category_id` (restrict, nullable), `variety_name`, `season_label`, `sowing_date`, `expected_harvest_date`, `actual_harvest_date`, `harvest_quantity`, `harvest_unit` (both or neither), `status`, `notes`, `created_at`, `updated_at`. Unique `(id, field_id)`.

- Status: `planned` → `active` → `harvested` → `closed`. `planned` and `active` may also go straight to `closed`. `closed` is final.
- `harvested` requires `actual_harvest_date`. Harvest dates may not precede sowing.
- Dates are calendar dates. Overlapping cycles are allowed (intercropping).

### `field_soil_observations` and `field_soil_measurements` (new)
- Observation: `id`, `field_id`, `crop_cycle_id`, `observed_on` date, `source` (`lab_report`, `soil_health_card`, `test_kit`, `other`), `ph` (0–14, nullable), `notes`, `created_by_user_id`, `created_at`, `voided_at`, `void_reason`.
- Measurement: `observation_id`, `parameter_code` (`N`, `P`, `K`, `OC`, `EC`), `value` ≥ 0, `unit_code` (`kg_per_ha`, `mg_per_kg`, `percent`, `ds_per_m`), `method`. Unique `(observation_id, parameter_code)`.
- Values are stored as entered. No unit conversion. An observation needs a pH or at least one measurement.

### `field_activities` (new)
`id`, `field_id`, `crop_cycle_id`, `activity_type` (`sowing`, `irrigation`, `fertilization`, `pest_control`, `weeding`, `harvest`, `other`), `occurred_at`, `notes` (≤ 2000), `created_by_user_id`, `created_at`, `voided_at`, `void_reason`.

In soil and activity tables, `(crop_cycle_id, field_id)` references `field_crop_cycles(id, field_id)`, so a cycle from another field is rejected by the database.

### `prediction_records` (new)
`id`, `farmer_id` → `farmers` cascade, `field_id` (nullable), `crop_cycle_id` (nullable, same composite rule), `module_id` (`M01`–`M05`), `prediction_type`, `model_version`, `artifact_ref` (nullable), `input_snapshot` jsonb, `result` jsonb, `confidence` (nullable, only if the model returns one), `explanation` jsonb (nullable), `limitation` text, `media_ref` (nullable, private, used from R08), `created_at`.

- Immutable. Reading history never re-runs a model.
- **M06 mandi forecasts are not field records.** They need their own table keyed by market, commodity, variety, unit, historical cutoff, horizon and source. That shape is reserved and not created in R02.

## 4. Ownership and privacy

1. All routes below require the farmer role. Buyer and admin get 403, anonymous gets 401.
2. Ownership comes from the token only. Request bodies reject `farmer_id` and other unknown keys.
3. A record that does not exist and a record owned by someone else return the same 404.
4. Child routes check the parent field's owner **and** that the child belongs to that field.
5. Field geometry is private. It is never returned to buyers and never logged. A marketplace listing gets no field link in R02; a public listing location is a separate, coarse, consented value (R05/R06).

## 5. API contract

Coordinates are GeoJSON `[longitude, latitude]` in WGS84. Areas are square metres (`area_sq_m`), with `area_hectares` alongside. Invalid geometry returns 422 `INVALID_GEOMETRY`; nothing is repaired silently. New rule: a polygon under 1 m² is rejected.

Lists use `{items, total, page, page_size, pages}` with `page_size` 1–100.

| Method and path (under `/api/v1`) | Notes |
|---|---|
| `GET`, `POST /farms` | `{name, locality?, location?}` |
| `GET`, `PATCH /farms/{farm_id}` | |
| `POST /farms/{farm_id}/archive`, `/restore` | archive returns 409 while the farm has active fields |
| `GET /fields?farm_id&include_archived` | |
| `POST /fields` | `{name, farm_id?, geometry, area_hectares?, notes?}`; `area_hectares` only for a Point |
| `GET /fields/{field_id}` | returns archived fields, read-only |
| `PATCH /fields/{field_id}` | `{revision, name?, farm_id?, geometry?, notes?}`; `farm_id: null` removes from farm |
| `POST /fields/{field_id}/archive`, `/restore` | |
| `GET /fields/{field_id}/revisions` | |
| `GET`, `POST /fields/{field_id}/crop-cycles`; `GET`, `PATCH .../{id}` | |
| `GET`, `POST /fields/{field_id}/soil-observations`; `POST .../{id}/void` | |
| `GET`, `POST /fields/{field_id}/activities`; `POST .../{id}/void` | |
| `GET /fields/{field_id}/timeline?cursor&limit` | `{items, next_cursor}`, newest first |
| `GET /predictions?field_id&module_id`; `GET /predictions/{id}` | read only |

**Field response:** `{id, farm_id, name, notes, geometry, area_sq_m, area_hectares, area_source, revision, created_at, updated_at, archived_at}`.

**Timeline item:** `{id, kind, occurred_at, precision, voided, data}`. `kind` is `field_created`, `geometry_revised`, `sowing`, `harvest`, `soil_observation`, `activity` or `prediction`. It is derived from the source tables, not stored twice. `precision` is `date` or `time`. Order is `(occurred_at, kind, id)`, so ties page without gaps or duplicates.

**Errors** (each must be added to the safe-detail allowlist in `app/core/errors.py`):

| Status | Detail |
|---|---|
| 404 | `Farm not found`, `Field not found`, `Crop cycle not found`, `Record not found`, `Prediction not found` |
| 409 | `Field is archived`, `Field was changed elsewhere. Reload and try again`, `Farm has active fields`, `Invalid crop cycle status change`, `Record is already voided` |

The geometry error handler currently looks for `geojson` in the error path. It must also recognise `geometry`.

**Compatibility:** the nine `/maps/farms` routes keep their paths, shapes and status codes. Feature properties gain `farm_id`, `area_sq_m` and `revision`. Behaviour changes: delete archives (D2), and archived rows disappear from these routes, the weather farm route and analytics counts.

**Prediction recording (D5, D6):** `POST` recommendation routes accept optional `?field_id=&crop_cycle_id=`. Ownership is checked before the model is called. On success the validated input and returned result are saved (with or without a field) and the response carries `X-Prediction-Record-Id`, which is added to the CORS exposed headers. If saving fails, the prediction is still returned without the header and the UI says it was not saved. A failed model call saves nothing.

## 6. Migration sequence

| Revision | Content | Downgrade effect |
|---|---|---|
| `005_farms_and_field_columns` | `farms`; new field columns; backfill `area_sq_m` (polygons) and `updated_at` | archived fields reappear; farm grouping is lost |
| `006_field_geometry_revisions` | table; copy each current geometry as revision 1 | former boundaries are lost |
| `007_field_history` | crop cycles, soil, activities | recorded history is lost |
| `008_prediction_records` | prediction records | prediction history is lost |

Upgrades keep every existing id, name, geometry and area. Downgrades are for disposable databases; on real data they need a backup first.

## 7. Frontend

| Route | Purpose |
|---|---|
| `/maps` | Map workspace: field list beside map; draw, drag, add and remove vertices; undo; keyboard coordinate entry |
| `/farms` | Farms and their fields, including ungrouped and archived |
| `/fields/:fieldId` | Overview, crops, soil, activity, predictions, timeline |
| `/farmer` | Field-centred dashboard from real records only |

Shared components: polygon editor, field card, timeline, record forms, a generic prediction record card (renders stored input and result), and one set of loading, empty, error and success states. Built on the tokens in `FRONTEND_DESIGN_AND_UX_MASTER.md`. No new map library. Vertex editing covers a single outer ring; multipolygons and holes display read-only.

## 8. Test fixtures and acceptance

**Fixtures:** farmer A, farmer B and a buyer. A has one farm, a polygon field, a point field, an archived field and one of each child record. B has one field. A known square near 23°N, 0.001° per side, is the area reference.

R02 is accepted only when all of these pass:

1. Upgrade from `004` preserves existing point and polygon rows; upgrade → downgrade → upgrade runs cleanly.
2. B gets 404 on every A route and never sees A's data in a list; buyer 403; anonymous 401.
3. Reference polygon area is within 0.5% of a geodesic reference computed outside PostGIS.
4. Self-intersecting, unclosed, out-of-range, near-zero-area and oversized geometries return 422 and write nothing.
5. A stale revision returns 409 and changes nothing.
6. Archive hides the field from lists, map, nearby, weather and analytics; history stays readable; writes return 409; restore works.
7. A crop cycle from another field is rejected.
8. Timeline paging has no gaps or duplicates, including tied times.
9. `EXPLAIN` on a seeded set shows nearby and intersect queries using the GiST index.
10. Prediction records match the exact input and result, cannot be created by a client, and are absent after a failed model call.
11. Existing backend security, integration and frontend tests still pass.
12. Field workflows work by keyboard and at 360, 768 and 1280 px.

## 9. Order of work after approval

| Step | Content |
|---|---|
| R02.2 | Migrations 005–006, field and farm APIs, archive and revisions |
| R02.3 | Polygon editor and map workspace |
| R02.4 | Migration 007, crop cycle, soil, activity and timeline APIs |
| R02.5 | Migration 008, prediction records, field detail pages |
| R02.6 | Two-account PostGIS verification |
| R02.7 | Documentation, scoped commits, contract handoff |

## 10. Verification status and limits

Baseline on this machine, 27 December 2026:

| Check | Result |
|---|---|
| Backend security tests | 106 passed, 1 deprecation warning |
| Backend integration tests | 59 collected, **not run**: no authorized disposable database |
| Frontend tests | 45 passed (14 files) |
| Frontend lint and production build | passed |
| Browser verification, M01/M02 inference tests | not run |

The baseline needed two dependency fixes in `backend/requirements.txt`: `sqlalchemy[asyncio]` (SQLAlchemy 2.1 no longer installs `greenlet`) and `tzdata` (live weather time zones fail on Windows without it).

The owner's disposable instance is not available here. This machine has PostgreSQL 18 with PostGIS 3.6.2. With authorization, a new throwaway cluster can be created in its own directory on an unused loopback port, with database `krishinect_test_disposable` and role `krishinect_test`, leaving the server already on port 5432 untouched. PostgreSQL 16 / PostGIS 3.4 target compatibility would still be unverified.

## 11. Observations outside R02

- `GET /api/v1/weather/current` and `/forecast` require no sign-in. Review in R05.
- The `503 Weather data is currently unavailable` message is not in the safe-detail allowlist, so clients receive `Request failed`. Fix in R05.
- The master plan is at the repository root, not under `docs/engineering/`. The root `roadmap.md` is Git-ignored and absent from a clone.
