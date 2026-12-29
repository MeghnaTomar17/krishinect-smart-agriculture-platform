# KrishiNect GIS and farm management

GIS status is **partial**. See [GIS_GAP_ANALYSIS.md](engineering/GIS_GAP_ANALYSIS.md) for the full audit, verification boundaries, and farm-data schema proposal.

## Current storage and contract

- `FarmLocation.geometry` is PostGIS `GEOMETRY(Geometry,4326)` using GeoAlchemy2. Migration `001_initial.py` creates `idx_farm_locations_geometry` with GiST; each farmer can own multiple farm locations.
- GeoJSON coordinates are `[longitude, latitude]`, two dimensional and WGS84 / EPSG:4326. API accepts Point, Polygon and MultiPolygon only; it does not reproject coordinates.
- Shapely rejects unsupported types, empty or malformed coordinates, out-of-range/non-finite values, unclosed or short rings, invalid topology, and geometries over 10,000 positions.
- Polygon/MultiPolygon boundary area uses PostGIS geography area converted from square metres to hectares. Point locations retain an optional manually entered area.
- The browser map uses existing React Leaflet and attributed OpenStreetMap tiles; no new map account/key is required.

## Current API

- `GET /api/v1/maps/farms`: owner-scoped GeoJSON FeatureCollection retained for compatibility.
- `GET /api/v1/maps/farms/page?page=1&page_size=20`: owner-scoped, bounded farm page; page size max 100.
- `GET /api/v1/maps/farms/{farm_id}`: owner-scoped detail.
- `POST /api/v1/maps/farms`, `PUT /api/v1/maps/farms/{farm_id}`, `DELETE /api/v1/maps/farms/{farm_id}`: owner-scoped farm CRUD. Delete remains a hard delete inherited from the existing behavior; retention/audit policy requires an owner decision.
- `POST /api/v1/maps/farms/import`: owner-scoped atomic import of 1–100 named GeoJSON features, capped at 100,000 total coordinate positions.
- `GET /api/v1/maps/farms/intersecting?west=&south=&east=&north=&limit=50`: owner-scoped rectangle intersection, max 100 results; antimeridian-crossing boxes are unsupported.
- `GET /api/v1/maps/farms/nearby?latitude=&longitude=&radius_m=5000&limit=50`: owner-scoped exact geography distance, max 50 km and 100 results, with a GiST bounding prefilter.

All routes require a farmer role. Creation, detail, update, delete, import and spatial DB execution still need tests against a disposable PostGIS database.

## Current frontend

The farm map displays point, Polygon and MultiPolygon records, lets farmers select farms, place points, draw/replace simple polygon rings, view boundary-derived hectares, page the farm list, toggle location/boundary layers, and import/export GeoJSON. Server validation is authoritative. Drawing supports one exterior ring without holes; imported/API polygons may contain valid interior rings. Browser rendering and mobile touch behavior are not yet verified.

Leaflet marker icons are configured in `components/maps/MapContainer.tsx`; boundary drawing uses React Leaflet layers and map clicks without a drawing-plugin dependency.

## Farm management scope still missing

There are no farm-linked crop cycles/varieties, season records, sowing/harvest dates, activity history, or soil observations. Crop listings link to a farmer rather than a farm. Do not infer or fabricate these records. The proposed additive schema is documented in [GIS_GAP_ANALYSIS.md](engineering/GIS_GAP_ANALYSIS.md); review it before creating migrations.

## Related

- [Database schema](database-schema.md)
- [Current API reference](api-documentation.md)
- [Architecture decisions](engineering/ARCHITECTURE_DECISIONS.md)

## M03 owner-scoped observation map

M03 optional paired WGS84 coordinates are collected explicitly, not read from image EXIF. Field-linked points must be covered by the owned active polygon/multipolygon (boundary included); point-only field cannot validate containment, so omit location or leave unassigned. Existing field history and prediction records store classification metadata, and the M03 page displays markers for the selected history page. No schema changes or public sharing; external map tile provider can observe the viewed area. Browser and PostGIS integration verification remain pending; see `engineering/M03_PLATFORM_INTEGRATION_ACCEPTANCE.md`.
