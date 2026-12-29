"""Unit-only fixtures; never imported into any database or presented as market data."""
import csv
import io

import pytest

from app.services.agmarknet_sync import attach_locations, normalize_records, read_export
from app.models.crop_category import CropCategory
from app.services.mandi_import import ImportFormatError, parse_row, plan_market_commodities


def _normalized():
    return normalize_records([dict(state="Fixture", district="Test district", market="Test market",
        commodity="Wheat", variety="Fixture", grade="Fixture", arrival_date="01/12/2025",
        min_price="1", modal_price="2", max_price="3")], "quintal")


HEADER = b"state,district,market,latitude,longitude,location_source\n"


def test_ogd_encoded_price_columns():
    raw = (b"State,District,Market,Commodity,Variety,Grade,Arrival_Date,Min_x0020_Price,Max_x0020_Price,Modal_x0020_Price\n"
           b"Fixture,Test district,Test market,Wheat,Fixture,Fixture,01/12/2025,1,3,2\n")
    row = parse_row(next(csv.DictReader(io.StringIO(read_export(raw, "quintal").decode()))))
    assert (row["price_min"], row["price_modal"], row["price_max"]) == (1, 2, 3)


def test_ogd_ambiguous_price_columns_rejected():
    raw = (b"State,District,Market,Commodity,Variety,Grade,Arrival_Date,Min_x0020_Price,Min_Price,Max_x0020_Price,Modal_x0020_Price\n"
           b"Fixture,Test district,Test market,Wheat,Fixture,Fixture,01/12/2025,1,1,3,2\n")
    with pytest.raises(ImportFormatError, match="Ambiguous"):
        read_export(raw, "quintal")


def test_expansion_creates_only_exact_valid_new_market_names():
    wheat = CropCategory(name="Wheat", slug="wheat", mandi_only=False)
    row = next(csv.DictReader(io.StringIO(_normalized().decode())))
    rows = [row, {**row, "commodity": "Fixture A"}, {**row, "commodity": "fixture a"},
            {**row, "commodity": "Fixture-A"}, {**row, "commodity": "Fixture invalid", "price_modal": ""}]
    planned = plan_market_commodities(rows, [wheat])
    assert {item.name for item in planned} == {"Fixture A", "Fixture-A"}
    assert all(item.mandi_only is True for item in planned)
    assert len({item.slug for item in planned}) == 2
    assert not plan_market_commodities(rows, [wheat, *planned])
    assert wheat.mandi_only is False


def test_exact_identity_location_join_preserves_price_and_key():
    original = _normalized()
    enriched = attach_locations(original, HEADER + b"fixture,Test district,Test market,1,2,test-only\n")
    before = parse_row(next(csv.DictReader(io.StringIO(original.decode()))))
    after = parse_row(next(csv.DictReader(io.StringIO(enriched.decode()))))
    assert before == {**after, "location": None}
    assert after["location"] == (1, 2, "test-only")


@pytest.mark.parametrize("rows", [
    b"Fixture,Other district,Test market,1,2,test-only\n",
    b"Fixture,Test district,Test market,91,2,test-only\n",
    b"Fixture,Test district,Test market,1,2,\n",
    b"Fixture,Test district,Test market,1,2,test-only\nFixture,Test district,Test market,2,2,test-only\n",
])
def test_unverified_or_conflicting_crosswalk_rejected(rows):
    with pytest.raises(ImportFormatError):
        attach_locations(_normalized(), HEADER + rows)
