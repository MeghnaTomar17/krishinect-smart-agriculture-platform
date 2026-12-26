# Farm history data architecture review

**Review date:** 2026-11-14\
**Status:** Proposal only. No models, migrations, endpoints, or UI were added.

## Recommendation

Keep `farm_locations` as the authoritative farm/parcel record and add farm history as dependent records only after the farm deletion and retention policy is decided. A crop cycle represents one crop grown on one farm over a dated period. Activities and soil samples are separate records because they have different timelines, authorship, correction rules, and query patterns. Never derive farm history from marketplace listings, dashboard recommendations, or weather data.

The minimal future model is:

```text
farm_locations 1 ─── * farm_crop_cycles 1 ─── * farm_activities
       │                     │
       ├─────────────── * farm_activities (farm-level activity)
       └─────────────── * soil_samples 1 ─── * soil_measurements
```

Relationships to crop cycles from activities and soil samples are optional: a farmer may record work or take a sample without identifying a particular cycle. `farm_id` remains required on all child records so farm-scoped retrieval and retention remain explicit.

## Proposed entities

### `farm_crop_cycles`

One row represents a crop cycle, not a permanent crop assignment. Suggested fields:

| Field | Type / rule | Reason |
|---|---|---|
| `id` | UUID primary key | Stable reference for activity and observation records. |
| `farm_id` | UUID, non-null FK to `farm_locations.id` | Explicit farm ownership and tenant-scoped queries. |
| `crop_category_id` | FK to existing crop category, non-null | Reuse the existing canonical crop vocabulary. |
| `variety_name` | Nullable bounded text for first version | There is no approved variety catalog; do not invent a global catalog. Normalize whitespace; later migrate to a catalog only with an owner and identifiers. |
| `season_label` | Nullable bounded text | Season labels vary by region and crop. A universal season catalog is not justified until geography, locale, and controlled values are decided. |
| `sowing_date` | Nullable `DATE` | Actual dates may be unknown or recorded retrospectively. |
| `expected_harvest_date` | Nullable `DATE` | Planned estimate, distinct from an actual harvest. |
| `actual_harvest_date` | Nullable `DATE` | Observed completion date, distinct from a forecast. |
| `status` | Controlled value: `planned`, `active`, `harvested`, `cancelled` | Explicit lifecycle; disallow unsupported free-form states. Whether `draft` is needed depends on whether incomplete cycles are saved. |
| `created_at`, `updated_at` | timezone-aware timestamps, UTC | Standard audit timestamps. |

Dates need checks so an expected or actual harvest date cannot precede sowing when both are present. Do not constrain overlapping cycles or prevent two crops on one farm until intercropping, multiple parcels, and cycle definition are settled. Avoid storing a denormalized `farmer_id`; authorize through `farm_id -> farm_locations.farmer_id`. If a composite tenant FK is later selected, enforce its redundant owner key consistently rather than relying on application convention.

### `farm_activities`

An activity is a dated assertion about work or an event. Suggested fields: UUID `id`; required `farm_id`; optional `crop_cycle_id`; controlled `activity_type`; `occurred_at` (`timestamptz`); optional bounded `notes`; required `created_by_user_id`; `source` (`manual`, approved import, or system); `created_at`; and optional `updated_at` only if edits are allowed. Prefer correction by an explicit amended/superseding record or audit event over silently changing historical facts. Do not store credentials, unrestricted attachments, or sensitive personal data in notes.

Do not make activities append-only in the database until the product defines correction, deletion, and privacy erasure behavior. The name “activity history” alone does not settle those requirements.

### `soil_samples` and `soil_measurements`

Prefer a sample header plus measurement rows over one wide row with nullable columns. Soil labs and field kits return different subsets of metrics, units, depths, and methods.

`soil_samples`: UUID `id`; required `farm_id`; optional `crop_cycle_id`; `sampled_at` (`timestamptz`); optional `depth_from_cm` and `depth_to_cm`; optional `source`/lab name, method, sample reference, bounded notes; required `created_by_user_id`; `created_at`; and correction/audit metadata after policy is approved.

`soil_measurements`: UUID `id`; required `sample_id`; controlled `parameter_code`; finite numeric `value`; canonical `unit_code`; optional raw value and raw unit for provenance where conversion is approved. A unique key on `(sample_id, parameter_code)` is appropriate only if the business confirms at most one result per parameter and depth per sample; otherwise include replicate/depth identity. Unit and range validation must be parameter-specific. Soil pH is dimensionless, electrical conductivity needs a defined unit (for example dS/m), and nutrients need a specified basis and units; generic “soil value” columns would be ambiguous. Never silently convert without retaining method and source-unit provenance.

Do not accept laboratory measurements or agronomic thresholds until the platform chooses supported methods, canonical units, allowed ranges, and how corrections and lab reports are retained. No recommendation should be derived from these values in this schema milestone.

## Keys, indexes, and lifecycle

- Add indexes beginning with `farm_id` on each farm-scoped child table; add `(farm_id, occurred_at DESC)` for activity history, `(farm_id, sampled_at DESC)` for sample history, and `(farm_id, status)` or `(farm_id, crop_category_id)` only for demonstrated filters.
- Add an index on `farm_crop_cycles(crop_category_id)` only if category reverse lookup is required. Add indexes to FK columns according to actual FK/query use; PostgreSQL does not automatically index the referencing side of every FK.
- Keep geometry GiST indexing on `farm_locations`; do not duplicate geometry on history tables. History rows describe observations about a farm at a time, not a new spatial boundary.
- Set child FK delete behavior after the farm retention decision. Cascading deletion is simple but destroys history; `RESTRICT` prevents silent loss but may make current hard-delete farm behavior fail. Soft deletion requires an explicit retained/deleted state and access policy. This decision blocks a safe migration.
- Use UTC `timestamptz` for event instants and `DATE` for sowing/harvest calendar dates. Define whether dates mean the farmer's local calendar day before accepting timezone-based conversion.
- Use UUID keys and the existing SQLAlchemy/Alembic conventions. Keep future schema additive and reversible where data permits; do not make migration implementation part of this review.

## Service and API boundaries (future work only)

- A farmer may read or mutate child records only when the parent farm belongs to that authenticated farmer. Check ownership in the same service operation that loads/changes the child; do not trust client-supplied `farmer_id`.
- Future endpoints should be nested under a farm, for example `/farms/{farm_id}/crop-cycles` and `/farms/{farm_id}/activities`, with bounded pagination and stable ordering. Child detail/update/delete must verify both child ID and farm ID.
- Validate allowed status transitions and date ordering in request schemas and service logic, while using database constraints for invariant checks.
- Return only recorded values plus source/time metadata. Weather data, crop listings, and analytics must not be written as if they were farmer-entered history.
- A marketplace listing currently belongs to a farmer. A listing-to-farm relation would expose location/context and needs an explicit user flow, consent, privacy rules, and business purpose before being added.
- Keep farm boundary revision history as a separate decision. Current boundary replacement overwrites geometry; crop and soil history does not preserve former geometry.

## Analytics and weather use

These entities could later support counts by crop/status, cycle timing summaries, activity timelines, and soil-result trends. Such analytics need minimum sample sizes, date/window rules, units, and treatment of missing values before being exposed. Do not claim yields, profitability, or outcomes: there is no approved measured-yield model or linkage today.

Weather can be queried for a farm point/centroid at request time, but forecast values are external time-limited data rather than farm history. Persisting forecast snapshots requires a separate product, licensing, retention, and provenance decision. Do not use weather to infer sowing, harvest, or field activities.

## Decisions required before implementation

1. Farm hard-delete, soft-delete, restore, boundary revision, and history retention behavior.
2. Whether a cycle can be saved without sowing date; lifecycle states and allowed transitions; overlapping/intercropped cycle semantics.
3. Whether crop varieties and seasons will be free text or curated, and who governs each vocabulary by region.
4. Activity type vocabulary, correction/deletion policy, privacy-erasure behavior, and any attachment requirement.
5. Soil sample provenance, supported methods/parameters, canonical units/ranges, replicates/depths, correction policy, and whether raw lab reports are retained.
6. Whether dates are farmer-local calendar dates and how user locale/timezone is captured.
7. Whether listings may reference a farm and what location details are visible to buyers.

## Review conclusion

The crop-cycle and activity concepts are well-separated from spatial farm identity. Soil data needs a stronger provenance and units contract than a single `soil_observations` table implies, so the sample/measurement pair is recommended. The farm deletion and correction policies are blockers for choosing FK delete actions and audit fields. No existing data provides reliable crop-cycle, soil, yield, or farm-listing linkage, so backfill is not proposed. Proceed to implementation only after the listed product decisions and disposable PostGIS verification are available.
