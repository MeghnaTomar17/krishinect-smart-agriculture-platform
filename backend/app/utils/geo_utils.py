"""GeoJSON and PostGIS geometry conversion helpers."""

import math
from typing import Any

from geoalchemy2.shape import from_shape, to_shape
from shapely.geometry import mapping, shape
from shapely.geometry.base import BaseGeometry
from shapely.validation import explain_validity

SUPPORTED_GEOMETRIES = frozenset({"Point", "Polygon", "MultiPolygon"})
MAX_GEOMETRY_POSITIONS = 10_000


def _positions(coords: Any, depth: int = 0):
    if depth < 0:
        raise ValueError("Coordinate nesting does not match the geometry type")
    if depth == 0:
        if not isinstance(coords, (list, tuple)) or len(coords) != 2:
            raise ValueError("Coordinates must be 2D longitude/latitude positions")
        yield coords
        return
    if not isinstance(coords, (list, tuple)) or not coords:
        raise ValueError("Geometry contains an empty coordinate sequence")
    for item in coords:
        yield from _positions(item, depth - 1)


def validate_geojson_geometry(geojson_geometry: dict[str, Any]) -> BaseGeometry:
    """Validate supported WGS84 2D GeoJSON before converting or persisting it."""
    geometry_type = geojson_geometry.get("type")
    if geometry_type not in SUPPORTED_GEOMETRIES:
        raise ValueError("Geometry type must be Point, Polygon, or MultiPolygon")
    coordinates = geojson_geometry.get("coordinates")
    depths = {"Point": 0, "Polygon": 2, "MultiPolygon": 3}
    positions = []
    for position in _positions(coordinates, depths[geometry_type]):
        if len(positions) >= MAX_GEOMETRY_POSITIONS:
            raise ValueError(f"Geometry exceeds {MAX_GEOMETRY_POSITIONS} positions")
        positions.append(position)
    for position in positions:
        lng, lat = position
        if isinstance(lng, bool) or isinstance(lat, bool) or not isinstance(lng, (int, float)) or not isinstance(lat, (int, float)):
            raise ValueError("Coordinates must be numeric longitude/latitude pairs")
        if not math.isfinite(lng) or not math.isfinite(lat):
            raise ValueError("Coordinates must be finite")
        if not -180 <= lng <= 180 or not -90 <= lat <= 90:
            raise ValueError("Coordinates are outside WGS84 longitude/latitude bounds")

    if geometry_type == "Polygon":
        rings = coordinates
    elif geometry_type == "MultiPolygon":
        rings = [ring for polygon in coordinates for ring in polygon]
    else:
        rings = []
    for ring in rings:
        if len(ring) < 4:
            raise ValueError("Polygon rings require at least four positions")
        if ring[0] != ring[-1]:
            raise ValueError("Polygon rings must be closed")

    try:
        geometry = shape(geojson_geometry)
    except (TypeError, ValueError, KeyError) as exc:
        raise ValueError("GeoJSON coordinates are malformed") from exc
    if geometry.is_empty:
        raise ValueError("Empty geometries are not allowed")
    if not geometry.is_valid:
        raise ValueError(f"Invalid geometry: {explain_validity(geometry)}")
    return geometry


def geojson_geometry_to_element(geojson_geometry: dict[str, Any], srid: int = 4326):
    """Convert validated GeoJSON to a GeoAlchemy2 EWKT bind element."""
    geometry = validate_geojson_geometry(geojson_geometry)
    return from_shape(geometry, srid=srid)


def geometry_to_geojson(geometry_element: Any) -> dict[str, Any]:
    """Convert a GeoAlchemy2 geometry element to a GeoJSON geometry dict."""
    return mapping(to_shape(geometry_element))
