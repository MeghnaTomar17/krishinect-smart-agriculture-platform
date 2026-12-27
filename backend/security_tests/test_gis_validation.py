"""Database-free WGS84 GeoJSON validation and geodesic-area contract tests."""

import uuid
from types import SimpleNamespace

import pytest
from pydantic import ValidationError
from geoalchemy2.shape import to_shape

from app.schemas.map import GeoJSONGeometry
from app.services.field_access import save_boundary
from app.services.gis_service import GisService
from app.models.farm_location import FarmLocation
from app.utils.geo_utils import geojson_geometry_to_element, validate_geojson_geometry
from security_tests.async_helpers import run_immediate
from sqlalchemy.dialects import postgresql


def test_validates_point_and_supported_polygon_families():
    point = validate_geojson_geometry({"type": "Point", "coordinates": [77.2, 28.6]})
    polygon = validate_geojson_geometry({"type": "Polygon", "coordinates": [[[77, 28], [77.1, 28], [77.1, 28.1], [77, 28]]]})
    multi = validate_geojson_geometry({"type": "MultiPolygon", "coordinates": [[[[77, 28], [77.1, 28], [77.1, 28.1], [77, 28]]]]})

    assert point.geom_type == "Point"
    assert polygon.geom_type == "Polygon"
    assert multi.geom_type == "MultiPolygon"
    element = geojson_geometry_to_element({"type": "Point", "coordinates": [77.2, 28.6]})
    assert element.srid == 4326
    assert (to_shape(element).x, to_shape(element).y) == (77.2, 28.6)


@pytest.mark.parametrize("geometry", [
    {"type": "LineString", "coordinates": [[77, 28], [78, 29]]},
    {"type": "Point", "coordinates": [181, 28]},
    {"type": "Point", "coordinates": [77, float("nan")]},
    {"type": "Polygon", "coordinates": [[[77, 28], [77.1, 28], [77.1, 28.1]]]},
    {"type": "Polygon", "coordinates": [[[77, 28], [77.1, 28], [77.1, 28.1], [77.1, 28], [77, 28.1], [77, 28]]]},
    {"type": "Polygon", "coordinates": []},
])
def test_rejects_unsupported_or_malformed_geometry(geometry):
    with pytest.raises((ValueError, ValidationError)):
        GeoJSONGeometry.model_validate(geometry)


def test_polygon_area_query_uses_wgs84_geography_and_hectares():
    class FakeSession:
        statement = None
        added = []

        def add(self, item):
            self.added.append(item)

        async def flush(self):
            pass

        async def scalar(self, statement):
            self.statement = statement
            return 27_500.0

    db = FakeSession()
    field = FarmLocation(id=uuid.uuid4(), farmer_id=uuid.uuid4(), name="Plot", revision=1)
    geometry = {"type": "Polygon", "coordinates": [[[77, 28], [77.1, 28], [77.1, 28.1], [77, 28]]]}
    run_immediate(save_boundary(db, field, geometry, SimpleNamespace(id=uuid.uuid4())))
    sql = str(db.statement.compile(dialect=postgresql.dialect()))

    assert field.area_sq_m == 27_500.0
    assert field.area_hectares == 2.75
    assert "ST_Area" in sql
    assert "geography" in sql.lower()
    assert db.added[-1].revision == 1


class FakeResult:
    def __init__(self, farmer=None):
        self.farmer = farmer

    def scalar_one_or_none(self):
        return self.farmer

    def scalars(self):
        return self

    def all(self):
        return []


class FakeSpatialSession:
    def __init__(self, farmer):
        self.farmer = farmer
        self.statements = []

    async def execute(self, statement):
        self.statements.append(statement)
        return FakeResult(self.farmer if len(self.statements) == 1 else None)


@pytest.mark.parametrize("operation, expected", [
    ("farms_intersecting", ("ST_Intersects", "farm_locations.farmer_id", "LIMIT")),
    ("farms_nearby", ("ST_DWithin", "farm_locations.farmer_id", "farm_locations.geometry &&", "LIMIT")),
])
def test_spatial_queries_are_owner_scoped_and_bounded(operation, expected):
    user = SimpleNamespace(id=uuid.uuid4())
    farmer = SimpleNamespace(id=uuid.uuid4())
    db = FakeSpatialSession(farmer)
    service = GisService()
    if operation == "farms_intersecting":
        result = service.farms_intersecting(db, user, 73, 18, 74, 19, 25)
    else:
        result = service.farms_nearby(db, user, 18.5, 73.8, 5_000, 25)

    run_immediate(result)
    sql = db.statements[-1].compile(dialect=postgresql.dialect()).string
    assert all(fragment in sql for fragment in expected)


def test_farm_detail_query_constrains_farm_and_owner():
    from fastapi import HTTPException

    user = SimpleNamespace(id=uuid.uuid4())
    db = FakeSpatialSession(SimpleNamespace(id=uuid.uuid4()))
    with pytest.raises(HTTPException) as error:
        run_immediate(GisService().get_farm(db, user, uuid.uuid4()))

    sql = db.statements[-1].compile(dialect=postgresql.dialect()).string
    assert error.value.status_code == 404
    assert f"{FarmLocation.__tablename__}.farmer_id" in sql
    assert f"{FarmLocation.__tablename__}.id" in sql
