"""
KrishiNect - models/farm_location.py

Purpose:
    Geospatial farm parcel storage using PostGIS geometry.

Responsibilities:
    - Point or polygon geometry (GeoAlchemy2)
    - Link to farmer, optional farm name and area

Future Dependencies:
    - gis_service, maps router, geo_utils.py
    - docs/gis-module.md

TODOs:
    - Use Geometry column SRID 4326, GiST index
"""

from typing import Any, Optional


class FarmLocationModelPlaceholder:
    id: Optional[str] = None
    farmer_id: Optional[str] = None
    name: str = ""
    geometry: Any = None  # TODO: WKT/GeoJSON via GeoAlchemy2
    area_hectares: Optional[float] = None
