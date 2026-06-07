"""
KrishiNect - schemas/map.py

Purpose:
    GIS/GeoJSON DTOs for farm locations.

Future Dependencies:
    - maps router, gis_service, FarmMap.tsx

TODOs:
    - GeoJSON FeatureCollection schema validation
"""

class FarmLocationCreatePlaceholder:
    name: str = ""
    geojson: dict | None = None  # type: ignore[type-arg]
