"""Provenance, idempotency, series separation and proximity for imported prices."""

from datetime import date, timedelta

import pytest
from sqlalchemy import func, select

from app.database.seed import seed_categories
from app.models.mandi_price import MandiPrice
from app.services.mandi_import import ImportFormatError, import_prices

API = "/api/v1"
HEADER = (
    "market_key,market_name,state,district,commodity,variety,price_date,unit,"
    "price_min,price_modal,price_max,latitude,longitude,location_source\n"
)


def _csv(*rows: str) -> bytes:
    return (HEADER + "\n".join(rows) + "\n").encode()


def _day(days_ago: int) -> str:
    return (date.today() - timedelta(days=days_ago)).isoformat()


def _rows(scope):
    state, district, crop = scope["state"], scope["district"], scope["slug"]
    return [
        f"pune-1,Test Mandi Pune,{state},{district},{crop},Lokwan,{_day(2)},quintal,2000,2100,2200,18.52,73.86,test fixture",
        f"pune-1,Test Mandi Pune,{state},{district},{crop},Lokwan,{_day(1)},quintal,2050,2150,2250,18.52,73.86,test fixture",
        f"pune-1,Test Mandi Pune,{state},{district},{crop},Sharbati,{_day(3)},quintal,3000,3100,3200,,,",
        f"nag-1,Test Mandi Nagpur,{state},Other {district},{crop},Lokwan,{_day(1)},quintal,2000,2100,2200,,,",
    ]


@pytest.mark.asyncio
async def test_import_is_idempotent_and_rejects_bad_rows(isolated_test_session, mandi_scope):
    await seed_categories(isolated_test_session)
    bad = [
        f"x,Bad,Maharashtra,Pune,wheat,,{_day(1)},quintal,300,200,100,,,",
        f"x,Bad,Maharashtra,Pune,unobtainium,,{_day(1)},quintal,1,2,3,,,",
        f"x,Bad,Maharashtra,Pune,wheat,,{_day(1)},bushel,1,2,3,,,",
        f"x,Bad,Maharashtra,Pune,wheat,,{_day(1)},quintal,,2,3,,,",
    ]
    content = _csv(*_rows(mandi_scope), *bad)
    first = await import_prices(isolated_test_session, content, source=mandi_scope["source"], licence="test fixture")
    assert (first.inserted_count, first.rejected_count) == (4, 4)
    assert [item["line"] for item in first.rejections] == [6, 7, 8, 9]

    again = await import_prices(isolated_test_session, content, source=mandi_scope["source"], licence="test fixture")
    assert (again.inserted_count, again.updated_count, again.unchanged_count) == (0, 0, 4)

    corrected = _csv(_rows(mandi_scope)[0].replace("2100,2200", "2120,2200"))
    fix = await import_prices(isolated_test_session, corrected, source=mandi_scope["source"], licence="test fixture")
    assert fix.updated_count == 1
    assert await isolated_test_session.scalar(
        select(func.count(MandiPrice.id)).where(MandiPrice.source == mandi_scope["source"])
    ) == 4

    with pytest.raises(ImportFormatError):
        await import_prices(isolated_test_session, b"a,b\n1,2\n", source="s", licence="l")
    with pytest.raises(ImportFormatError):
        await import_prices(isolated_test_session, content, source="s", licence=" ")

    # Strict snapshot mode cannot commit valid rows ahead of a later rejection.
    strict_source = mandi_scope["source"] + "-strict"
    with pytest.raises(ImportFormatError, match="Snapshot row"):
        await import_prices(isolated_test_session, content, source=strict_source, licence="test fixture", strict=True, commit=False)
    await isolated_test_session.rollback()
    assert await isolated_test_session.scalar(select(func.count(MandiPrice.id)).where(MandiPrice.source == strict_source)) == 0
    assert await isolated_test_session.scalar(select(func.count(MandiPrice.id)).where(MandiPrice.source == mandi_scope["source"])) == 4


@pytest.mark.asyncio
async def test_history_nearby_and_source_status(client, isolated_test_session, mandi_scope):
    await seed_categories(isolated_test_session)
    await import_prices(isolated_test_session, _csv(*_rows(mandi_scope)), source=mandi_scope["source"], licence="test fixture")
    # Unrelated market at the same position is legitimately returned without crop filtering.
    control_source = mandi_scope["source"] + "-control"
    control_row = _rows(mandi_scope)[0].replace(mandi_scope["slug"], "wheat").replace("Test Mandi Pune", "Unrelated nearby market")
    await import_prices(isolated_test_session, _csv(control_row), source=control_source, licence="test fixture")

    history = (
        await client.get(f"{API}/mandi/history", params={"crop_id":mandi_scope["crop_id"], "state":mandi_scope["state"], "district":mandi_scope["district"]})
    ).json()
    assert history["series_count"] == 2
    assert history["series"]["variety"] == "Lokwan"
    assert [point["price_modal"] for point in history["points"]] == ["2100.00", "2150.00"]

    pos = {"latitude":18.52,"longitude":73.86,"radius_km":25}
    nearby = (await client.get(f"{API}/mandi/markets/nearby",params=pos|{"crop_id":mandi_scope["crop_id"]})).json()
    assert [market["name"] for market in nearby] == ["Test Mandi Pune"]
    assert nearby[0]["distance_km"] == 0.0
    assert all(p["crop_id"] == mandi_scope["crop_id"] for p in nearby[0]["latest_prices"])
    far = (await client.get(f"{API}/mandi/markets/nearby",params={"latitude":28.6,"longitude":77.2,"radius_km":25,"crop_id":mandi_scope["crop_id"]})).json()
    assert far == []

    status = (await client.get(f"{API}/mandi/sources")).json()
    by_source = {row["source"]:row for row in status}
    assert by_source[mandi_scope["source"]]["is_stale"] is False
    assert by_source[control_source]["is_stale"] is False


def test_advisories_apply_documented_thresholds():
    from app.schemas.weather import ForecastDay
    from app.services.weather_service import forecast_advisories

    day = ForecastDay(
        date=date.today(), min_temperature_c=25, max_temperature_c=41, precipitation_mm=12,
        precipitation_probability_percent=40, max_wind_speed_kmh=10, weather_code=61,
    )
    assert [item.code for item in forecast_advisories([day])] == ["rain", "heat"]


@pytest.mark.asyncio
async def test_price_list_filters_by_market_variety_unit_and_date(client, isolated_test_session, mandi_scope):
    await seed_categories(isolated_test_session)
    await import_prices(isolated_test_session, _csv(*_rows(mandi_scope)), source=mandi_scope["source"], licence="test fixture")
    everything = (await client.get("/api/v1/mandi/prices", params={"page_size":50,"crop_id":mandi_scope["crop_id"]})).json()["items"]
    assert len(everything)==4
    sample = next(item for item in everything if item["source"] == mandi_scope["source"])

    async def total(**params):
        return (await client.get("/api/v1/mandi/prices", params=params|{"crop_id":mandi_scope["crop_id"]})).json()["total"]

    assert await total(market=sample["mandi_name"][1:-1].upper()) >= 1
    assert await total(market="%") == 0
    assert await total(variety="no-such-variety") == 0
    assert await total(unit=sample["unit"]) >= 1
    assert await total(from_date=sample["price_date"], to_date=sample["price_date"]) >= 1
    assert await total(to_date="2000-01-01") == 0


@pytest.mark.asyncio
async def test_production_prices_exclude_unverified_and_separate_same_named_markets(client, isolated_test_session, monkeypatch, mandi_scope):
    from types import SimpleNamespace
    from app.services import mandi_service

    import uuid
    wheat = uuid.UUID(mandi_scope["crop_id"])
    rows = _rows(mandi_scope)[:2]
    other = rows[1].replace("pune-1,", "pune-2,").replace("2050,2150,2250", "4050,4150,4250")
    await import_prices(isolated_test_session, _csv(*rows, other), source=mandi_scope["source"], licence="test fixture")
    legacy_state=mandi_scope["state"]+" legacy"
    isolated_test_session.add(MandiPrice(crop_id=wheat, state=legacy_state, district=mandi_scope["district"],
        mandi_name="Legacy", price_date=date.today(), price_min=1, price_modal=2, price_max=3))
    await isolated_test_session.commit()
    monkeypatch.setattr(mandi_service, "get_settings", lambda: SimpleNamespace(APP_ENV="production"))
    response = await client.get(f"{API}/mandi/prices",params={"crop_id":str(wheat)})
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 3
    assert all(row["source"] == mandi_scope["source"] and row["import_run_id"] and not row["is_stale"] for row in items)
    filters = (await client.get(f"{API}/mandi/filters")).json()
    assert legacy_state not in filters["states"] and mandi_scope["state"] in filters["states"]
    params = {"crop_id": str(wheat), "state":mandi_scope["state"], "district":mandi_scope["district"]}
    history = (await client.get(f"{API}/mandi/history", params=params)).json()
    assert history["series_count"] == 2
    assert history == (await client.get(f"{API}/mandi/history", params=params)).json()
    cards = (await client.get(f"{API}/mandi/dashboard",params={"state":mandi_scope["state"]})).json()
    assert len(cards) == 2 and len({card["market_id"] for card in cards}) == 2
    latest = {card["latest_modal"]: card for card in cards}
    assert latest["2150.00"]["previous_modal"] == "2100.00"
    assert latest["4150.00"]["previous_modal"] is None
    nearby = await client.get(f"{API}/mandi/markets/nearby", params={"latitude":18.52,"longitude":73.86,"radius_km":25,"crop_id":str(wheat)})
    assert nearby.status_code == 200
    assert len(nearby.json()) == 2
