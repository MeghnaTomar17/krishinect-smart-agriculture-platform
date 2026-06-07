# KrishiNect GIS Module

## Goals (Phase 1)

- Store farmer farm locations in **PostGIS**
- Expose **GeoJSON** via REST API
- Render maps in the SPA with **Leaflet** + **react-leaflet**

## Backend Components

| File | Role |
|------|------|
| `models/farm_location.py` | Geometry column (SRID 4326) |
| `schemas/map.py` | GeoJSON DTO validation |
| `services/gis_service.py` | CRUD, GeoJSON serialization |
| `routers/maps.py` | `/api/v1/maps/farms` |
| `utils/geo_utils.py` | WKT ↔ GeoJSON helpers |

## PostGIS Conventions

- Default SRID: **4326** (WGS84) — see `core/config.py` `SRID_DEFAULT`
- Index: **GiST** on `geometry`
- Accept GeoJSON in API; persist via GeoAlchemy2

## API Contract (Planned)

**Create farm**

```json
POST /api/v1/maps/farms
{
  "name": "North Field",
  "geojson": {
    "type": "Feature",
    "geometry": { "type": "Point", "coordinates": [77.2, 28.6] },
    "properties": {}
  }
}
```

**List farms (farmer)**

```json
GET /api/v1/maps/farms
{
  "type": "FeatureCollection",
  "features": []
}
```

## Frontend Components

| File | Role |
|------|------|
| `pages/maps/FarmMap.tsx` | Full-page map |
| `components/maps/MapContainer.tsx` | Leaflet wrapper |
| `hooks/useMap.ts` | Load farm GeoJSON |
| `services/mapService.ts` | API client |

## Leaflet Notes

- CSS loaded in `frontend/index.html`
- TODO: fix default marker icons in Vite bundler
- Future: draw plugin for polygon farms

## Security

- Farmers may only read/write **own** `farm_locations`
- Buyers: optional read access for listings near farms (product decision)

## Phase 2 GIS Enhancements

- Soil layer overlays
- Weather raster tiles
- Irrigation zone polygons from `irrigation_engine`

## Related

- [database-schema.md](./database-schema.md) — `farm_locations` table
- [architecture.md](./architecture.md)
