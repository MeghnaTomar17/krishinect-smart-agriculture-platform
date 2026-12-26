"""Farm geospatial CRUD service."""

import math
import uuid
from typing import Any

from fastapi import HTTPException, status
from geoalchemy2 import Geography
from sqlalchemy import cast, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.farm_location import FarmLocation
from app.models.farmer import Farmer
from app.models.user import User
from app.schemas.map import FarmLocationCreate, FarmLocationPage, FarmLocationUpdate, GeoJSONFeatureCollection
from app.utils.geo_utils import geojson_geometry_to_element, geometry_to_geojson

class GisService:
    async def list_farms(self, db: AsyncSession, user: User) -> GeoJSONFeatureCollection:
        farmer = await self._get_farmer_for_user(db, user)
        result = await db.execute(
            select(FarmLocation)
            .where(FarmLocation.farmer_id == farmer.id)
            .order_by(FarmLocation.created_at.desc())
        )
        farms = result.scalars().all()
        features = [self._farm_to_feature(farm) for farm in farms]
        return GeoJSONFeatureCollection(features=features)

    async def list_farms_page(self, db: AsyncSession, user: User, page: int, page_size: int) -> FarmLocationPage:
        farmer = await self._get_farmer_for_user(db, user)
        total = await db.scalar(select(func.count(FarmLocation.id)).where(FarmLocation.farmer_id == farmer.id)) or 0
        result = await db.execute(
            select(FarmLocation).where(FarmLocation.farmer_id == farmer.id)
            .order_by(FarmLocation.created_at.desc(), FarmLocation.id).offset((page - 1) * page_size).limit(page_size)
        )
        return FarmLocationPage(
            features=[self._farm_to_feature(farm) for farm in result.scalars().all()],
            page=page, page_size=page_size, total=total, pages=(total + page_size - 1) // page_size,
        )

    async def get_farm(self, db: AsyncSession, user: User, farm_id: uuid.UUID) -> dict[str, Any]:
        return self._farm_to_feature(await self._get_owned_farm(db, user, farm_id))

    async def farms_intersecting(
        self, db: AsyncSession, user: User, west: float, south: float, east: float, north: float, limit: int
    ) -> GeoJSONFeatureCollection:
        farmer = await self._get_farmer_for_user(db, user)
        envelope = func.ST_MakeEnvelope(west, south, east, north, 4326)
        result = await db.execute(
            select(FarmLocation).where(
                FarmLocation.farmer_id == farmer.id,
                FarmLocation.geometry.ST_Intersects(envelope),
            ).order_by(FarmLocation.created_at.desc(), FarmLocation.id).limit(limit)
        )
        return GeoJSONFeatureCollection(features=[self._farm_to_feature(item) for item in result.scalars().all()])

    async def farms_nearby(
        self, db: AsyncSession, user: User, latitude: float, longitude: float, radius_m: float, limit: int
    ) -> GeoJSONFeatureCollection:
        farmer = await self._get_farmer_for_user(db, user)
        point = func.ST_SetSRID(func.ST_MakePoint(longitude, latitude), 4326)
        geography = cast(FarmLocation.geometry, Geography(srid=4326))
        point_geography = cast(point, Geography(srid=4326))
        # The degree-based box is a cheap GiST prefilter; geography performs exact meter distance.
        delta_lat = radius_m / 110_000
        furthest_latitude = min(89.9, abs(latitude) + delta_lat)
        delta_lng = min(180.0, delta_lat / max(0.01, abs(math.cos(math.radians(furthest_latitude)))))
        south, north = max(-90.0, latitude - delta_lat), min(90.0, latitude + delta_lat)
        west, east = longitude - delta_lng, longitude + delta_lng
        if delta_lng >= 180:
            bounds_filter = FarmLocation.geometry.op("&&")(func.ST_MakeEnvelope(-180, south, 180, north, 4326))
        elif west < -180:
            bounds_filter = or_(
                FarmLocation.geometry.op("&&")(func.ST_MakeEnvelope(west + 360, south, 180, north, 4326)),
                FarmLocation.geometry.op("&&")(func.ST_MakeEnvelope(-180, south, east, north, 4326)),
            )
        elif east > 180:
            bounds_filter = or_(
                FarmLocation.geometry.op("&&")(func.ST_MakeEnvelope(west, south, 180, north, 4326)),
                FarmLocation.geometry.op("&&")(func.ST_MakeEnvelope(-180, south, east - 360, north, 4326)),
            )
        else:
            bounds_filter = FarmLocation.geometry.op("&&")(func.ST_MakeEnvelope(west, south, east, north, 4326))
        result = await db.execute(
            select(FarmLocation).where(
                FarmLocation.farmer_id == farmer.id,
                bounds_filter,
                func.ST_DWithin(geography, point_geography, radius_m),
            ).order_by(func.ST_Distance(geography, point_geography), FarmLocation.id).limit(limit)
        )
        return GeoJSONFeatureCollection(features=[self._farm_to_feature(item) for item in result.scalars().all()])

    async def create_farm(
        self,
        db: AsyncSession,
        user: User,
        payload: FarmLocationCreate,
    ) -> dict[str, Any]:
        farmer = await self._get_farmer_for_user(db, user)
        geometry = geojson_geometry_to_element(payload.geojson.geometry.model_dump())
        farm = FarmLocation(
            farmer_id=farmer.id,
            name=payload.name.strip(),
            geometry=geometry,
            area_hectares=payload.area_hectares if payload.geojson.geometry.type == "Point" else None,
        )
        db.add(farm)
        if payload.geojson.geometry.type != "Point":
            await db.flush()
            farm.area_hectares = await self._boundary_area_hectares(db, farm.id)
        await db.commit()
        await db.refresh(farm)
        return self._farm_to_feature(farm)

    async def update_farm(
        self,
        db: AsyncSession,
        user: User,
        farm_id: uuid.UUID,
        payload: FarmLocationUpdate,
    ) -> dict[str, Any]:
        farm = await self._get_owned_farm(db, user, farm_id)
        if payload.name is not None:
            farm.name = payload.name.strip()
        old_geometry_type = self._geometry_type(farm)
        if payload.area_hectares is not None:
            if payload.geojson is None and old_geometry_type != "Point":
                raise HTTPException(status_code=422, detail="Boundary area is calculated from the polygon")
            farm.area_hectares = payload.area_hectares
        if payload.geojson is not None:
            farm.geometry = geojson_geometry_to_element(payload.geojson.geometry.model_dump())
            if payload.geojson.geometry.type != "Point":
                farm.area_hectares = None
                await db.flush()
                farm.area_hectares = await self._boundary_area_hectares(db, farm.id)
            else:
                if old_geometry_type != "Point":
                    farm.area_hectares = payload.area_hectares
                elif payload.area_hectares is not None:
                    farm.area_hectares = payload.area_hectares
        await db.commit()
        await db.refresh(farm)
        return self._farm_to_feature(farm)

    async def import_farms(self, db: AsyncSession, user: User, features: list[Any]) -> GeoJSONFeatureCollection:
        farmer = await self._get_farmer_for_user(db, user)
        created = []
        try:
            for feature in features:
                raw_name = feature.properties.get("name")
                if not isinstance(raw_name, str) or not raw_name.strip():
                    raise HTTPException(status_code=422, detail="Every imported farm needs a name property")
                name = raw_name.strip()
                geometry = feature.geometry.model_dump()
                point_area = feature.properties.get("area_hectares") if geometry["type"] == "Point" else None
                if point_area is not None and (
                    isinstance(point_area, bool)
                    or not isinstance(point_area, (int, float))
                    or not math.isfinite(point_area)
                    or point_area < 0
                ):
                    raise HTTPException(status_code=422, detail="Point area must be a finite nonnegative number")
                farm = FarmLocation(
                    farmer_id=farmer.id,
                    name=name,
                    geometry=geojson_geometry_to_element(geometry),
                    area_hectares=point_area,
                )
                db.add(farm)
                await db.flush()
                if geometry["type"] != "Point":
                    farm.area_hectares = await self._boundary_area_hectares(db, farm.id)
                created.append(farm)
            await db.commit()
            for farm in created:
                await db.refresh(farm)
            return GeoJSONFeatureCollection(features=[self._farm_to_feature(farm) for farm in created])
        except Exception:
            await db.rollback()
            raise

    async def delete_farm(
        self,
        db: AsyncSession,
        user: User,
        farm_id: uuid.UUID,
    ) -> None:
        farm = await self._get_owned_farm(db, user, farm_id)
        await db.delete(farm)
        await db.commit()

    def _farm_to_feature(self, farm: FarmLocation) -> dict[str, Any]:
        return {
            "type": "Feature",
            "id": str(farm.id),
            "geometry": geometry_to_geojson(farm.geometry),
            "properties": {
                "id": str(farm.id),
                "name": farm.name,
                "area_hectares": farm.area_hectares,
                "created_at": farm.created_at.isoformat(),
            },
        }

    def _geometry_type(self, farm: FarmLocation) -> str:
        from geoalchemy2.shape import to_shape
        return to_shape(farm.geometry).geom_type

    async def _boundary_area_hectares(self, db: AsyncSession, farm_id: uuid.UUID) -> float:
        area = await db.scalar(
            select(func.ST_Area(cast(FarmLocation.geometry, Geography(srid=4326))) / 10_000)
            .where(FarmLocation.id == farm_id)
        )
        return float(area or 0)

    async def _get_farmer_for_user(self, db: AsyncSession, user: User) -> Farmer:
        result = await db.execute(select(Farmer).where(Farmer.user_id == user.id))
        farmer = result.scalar_one_or_none()
        if farmer is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Farmer profile required",
            )
        return farmer

    async def _get_owned_farm(
        self,
        db: AsyncSession,
        user: User,
        farm_id: uuid.UUID,
    ) -> FarmLocation:
        farmer = await self._get_farmer_for_user(db, user)
        result = await db.execute(
            select(FarmLocation).where(
                FarmLocation.id == farm_id,
                FarmLocation.farmer_id == farmer.id,
            )
        )
        farm = result.scalar_one_or_none()
        if farm is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farm not found")
        return farm


gis_service = GisService()
