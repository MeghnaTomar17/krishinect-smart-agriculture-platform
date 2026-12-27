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


def _rows():
    return [
        f"pune-1,Test Mandi Pune,Maharashtra,Pune,wheat,Lokwan,{_day(2)},quintal,2000,2100,2200,18.52,73.86,test fixture",
        f"pune-1,Test Mandi Pune,Maharashtra,Pune,wheat,Lokwan,{_day(1)},quintal,2050,2150,2250,18.52,73.86,test fixture",
        f"pune-1,Test Mandi Pune,Maharashtra,Pune,wheat,Sharbati,{_day(3)},quintal,3000,3100,3200,,,",
        f"nag-1,Test Mandi Nagpur,Maharashtra,Nagpur,wheat,Lokwan,{_day(1)},quintal,2000,2100,2200,,,",
    ]


@pytest.mark.asyncio
async def test_import_is_idempotent_and_rejects_bad_rows(isolated_test_session):
    await seed_categories(isolated_test_session)
    bad = [
        f"x,Bad,Maharashtra,Pune,wheat,,{_day(1)},quintal,300,200,100,,,",
        f"x,Bad,Maharashtra,Pune,unobtainium,,{_day(1)},quintal,1,2,3,,,",
        f"x,Bad,Maharashtra,Pune,wheat,,{_day(1)},bushel,1,2,3,,,",
        f"x,Bad,Maharashtra,Pune,wheat,,{_day(1)},quintal,,2,3,,,",
    ]
    content = _csv(*_rows(), *bad)
    first = await import_prices(isolated_test_session, content, source="test-source", licence="test fixture")
    assert (first.inserted_count, first.rejected_count) == (4, 4)
    assert [item["line"] for item in first.rejections] == [6, 7, 8, 9]

    again = await import_prices(isolated_test_session, content, source="test-source", licence="test fixture")
    assert (again.inserted_count, again.updated_count, again.unchanged_count) == (0, 0, 4)

    corrected = _csv(_rows()[0].replace("2100,2200", "2120,2200"))
    fix = await import_prices(isolated_test_session, corrected, source="test-source", licence="test fixture")
    assert fix.updated_count == 1
    assert await isolated_test_session.scalar(
        select(func.count(MandiPrice.id)).where(MandiPrice.source == "test-source")
    ) == 4

    with pytest.raises(ImportFormatError):
        await import_prices(isolated_test_session, b"a,b\n1,2\n", source="s", licence="l")
    with pytest.raises(ImportFormatError):
        await import_prices(isolated_test_session, content, source="s", licence=" ")


@pytest.mark.asyncio
async def test_history_nearby_and_source_status(client, isolated_test_session):
    categories = await seed_categories(isolated_test_session)
    wheat = next(item for item in categories if item.slug == "wheat").id
    await import_prices(isolated_test_session, _csv(*_rows()), source="test-source", licence="test fixture")

    history = (
        await client.get(f"{API}/mandi/history?crop_id={wheat}&state=Maharashtra&district=Pune")
    ).json()
    assert history["series_count"] == 2
    assert history["series"]["variety"] == "Lokwan"
    assert [point["price_modal"] for point in history["points"]] == ["2100.00", "2150.00"]

    nearby = (await client.get(f"{API}/mandi/markets/nearby?latitude=18.52&longitude=73.86&radius_km=25")).json()
    assert [market["name"] for market in nearby] == ["Test Mandi Pune"]
    assert nearby[0]["distance_km"] == 0.0
    far = (await client.get(f"{API}/mandi/markets/nearby?latitude=28.6&longitude=77.2&radius_km=25")).json()
    assert far == []

    status = (await client.get(f"{API}/mandi/sources")).json()
    assert status[0]["source"] == "test-source"
    assert status[0]["is_stale"] is False


def test_advisories_apply_documented_thresholds():
    from app.schemas.weather import ForecastDay
    from app.services.weather_service import forecast_advisories

    day = ForecastDay(
        date=date.today(), min_temperature_c=25, max_temperature_c=41, precipitation_mm=12,
        precipitation_probability_percent=40, max_wind_speed_kmh=10, weather_code=61,
    )
    assert [item.code for item in forecast_advisories([day])] == ["rain", "heat"]


@pytest.mark.asyncio
async def test_price_list_filters_by_market_variety_unit_and_date(client, isolated_test_session):
    await seed_categories(isolated_test_session)
    await import_prices(isolated_test_session, _csv(*_rows()), source="test-source", licence="test fixture")
    everything = (await client.get("/api/v1/mandi/prices", params={"page_size": 50})).json()["items"]
    sample = next(item for item in everything if item["source"] == "test-source")

    async def total(**params):
        return (await client.get("/api/v1/mandi/prices", params=params)).json()["total"]

    assert await total(market=sample["mandi_name"][1:-1].upper()) >= 1
    assert await total(market="%") == 0
    assert await total(variety="no-such-variety") == 0
    assert await total(unit=sample["unit"]) >= 1
    assert await total(from_date=sample["price_date"], to_date=sample["price_date"]) >= 1
    assert await total(to_date="2000-01-01") == 0


@pytest.mark.asyncio
async def test_production_prices_exclude_unverified_and_separate_same_named_markets(client, isolated_test_session, monkeypatch):
    from types import SimpleNamespace
    from app.services import mandi_service

    categories = await seed_categories(isolated_test_session)
    wheat = next(item for item in categories if item.slug == "wheat").id
    rows = _rows()[:2]
    other = rows[1].replace("pune-1,", "pune-2,").replace("2050,2150,2250", "4050,4150,4250")
    await import_prices(isolated_test_session, _csv(*rows, other), source="test-source", licence="test fixture")
    isolated_test_session.add(MandiPrice(crop_id=wheat, state="Legacy state", district="Legacy district",
        mandi_name="Legacy", price_date=date.today(), price_min=1, price_modal=2, price_max=3))
    await isolated_test_session.commit()
    monkeypatch.setattr(mandi_service, "get_settings", lambda: SimpleNamespace(APP_ENV="production"))
    response = await client.get(f"{API}/mandi/prices")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 3
    assert all(row["source"] == "test-source" and row["import_run_id"] and not row["is_stale"] for row in items)
    filters = (await client.get(f"{API}/mandi/filters")).json()
    assert "Legacy state" not in filters["states"]
    params = {"crop_id": str(wheat), "state": "Maharashtra", "district": "Pune"}
    history = (await client.get(f"{API}/mandi/history", params=params)).json()
    assert history["series_count"] == 2
    assert history == (await client.get(f"{API}/mandi/history", params=params)).json()
    cards = (await client.get(f"{API}/mandi/dashboard")).json()
    assert len(cards) == 2 and len({card["market_id"] for card in cards}) == 2
    latest = {card["latest_modal"]: card for card in cards}
    assert latest["2150.00"]["previous_modal"] == "2100.00"
    assert latest["4150.00"]["previous_modal"] is None
    nearby = await client.get(f"{API}/mandi/markets/nearby", params={"latitude":18.52,"longitude":73.86,"radius_km":25})
    assert nearby.status_code == 200
    assert len(nearby.json()) == 2
