"""Shared test data builders."""


def square(lng: float = 77.0, lat: float = 23.0, size: float = 0.001) -> dict:
    """A closed axis-aligned GeoJSON polygon with its south-west corner at (lng, lat)."""

    return {
        "type": "Polygon",
        "coordinates": [[[lng, lat], [lng + size, lat], [lng + size, lat + size], [lng, lat + size], [lng, lat]]],
    }
