"""Validated, idempotent import of dated mandi prices from an approved CSV file.

Run ``python -m app.services.mandi_import --help``. Nothing imports at startup, and
this module downloads nothing: the operator supplies a file they are allowed to use.
"""

import argparse
import asyncio
import csv
import hashlib
import io
import math
import re
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_session_maker
from app.models.crop_category import CropCategory
from app.models.governance import AdminAuditEvent
from app.models.mandi_market import MandiImportRun, MandiMarket
from app.models.mandi_price import MandiPrice

REQUIRED_COLUMNS = (
    "market_key", "market_name", "state", "commodity", "price_date", "unit",
    "price_min", "price_modal", "price_max",
)
UNITS = frozenset({"kg", "quintal", "tonne"})
MAX_ROWS = 100_000
MAX_RECORDED_REJECTIONS = 100


class ImportFormatError(ValueError):
    """The file as a whole cannot be imported."""


def _text(row: dict, name: str, limit: int, *, required: bool = True) -> str:
    value = (row.get(name) or "").strip()
    if required and not value:
        raise ValueError(f"{name} is missing")
    if len(value) > limit:
        raise ValueError(f"{name} is too long")
    return value


def _price(row: dict, name: str) -> Decimal:
    try:
        value = Decimal(_text(row, name, 20))
    except InvalidOperation:
        raise ValueError(f"{name} is not a number") from None
    if not value.is_finite() or value < 0 or value >= Decimal("10000000000"):
        raise ValueError(f"{name} is out of range")
    return value.quantize(Decimal("0.01"))


def _location(row: dict) -> tuple[float, float, str] | None:
    latitude, longitude = (row.get("latitude") or "").strip(), (row.get("longitude") or "").strip()
    if not latitude and not longitude:
        return None
    lat, lng = float(latitude), float(longitude)
    if not (math.isfinite(lat) and math.isfinite(lng) and -90 <= lat <= 90 and -180 <= lng <= 180):
        raise ValueError("coordinates are out of range")
    return lat, lng, _text(row, "location_source", 255)


def parse_row(row: dict) -> dict:
    """Validate one CSV row. Missing prices are rejected, never stored as zero."""

    parsed = {
        "market_key": _text(row, "market_key", 128),
        "market_name": _text(row, "market_name", 255),
        "state": _text(row, "state", 128),
        "district": _text(row, "district", 128, required=False) or None,
        "commodity": _text(row, "commodity", 128).casefold(),
        "variety": _text(row, "variety", 128, required=False),
        "unit": _text(row, "unit", 32).casefold(),
        "price_date": date.fromisoformat(_text(row, "price_date", 10)),
        "price_min": _price(row, "price_min"),
        "price_modal": _price(row, "price_modal"),
        "price_max": _price(row, "price_max"),
        "location": _location(row),
    }
    if parsed["unit"] not in UNITS:
        raise ValueError("unit must be kg, quintal or tonne")
    if not parsed["price_min"] <= parsed["price_modal"] <= parsed["price_max"]:
        raise ValueError("prices must satisfy min <= modal <= max")
    if parsed["price_date"] > date.today():
        raise ValueError("price_date is in the future")
    return parsed


def plan_market_commodities(rows: list[dict], categories: list[CropCategory]) -> list[CropCategory]:
    """Create an exact-name plan for valid source rows, never guess semantic aliases."""
    known = {key.casefold() for item in categories for key in (item.name, item.slug)}
    candidates: dict[str, str] = {}
    for raw in rows:
        try:
            row = parse_row(raw)
        except ValueError:
            continue
        if row["commodity"] not in known:
            candidates.setdefault(row["commodity"], raw["commodity"].strip())
    planned = []
    for key, name in sorted(candidates.items()):
        stem = re.sub(r"[^a-z0-9]+", "-", key).strip("-")[:90].rstrip("-") or "commodity"
        slug = f"mandi-{stem}-{hashlib.sha256(key.encode('utf-8')).hexdigest()[:16]}"
        if slug in known or slug in candidates:
            raise ImportFormatError("Market commodity slug conflicts with an existing identity")
        known.add(slug)
        planned.append(CropCategory(id=uuid.uuid4(), name=name, slug=slug, mandi_only=True))
    return planned


async def import_prices(
    db: AsyncSession, content: bytes, *, source: str, licence: str, reference: str | None = None,
    actor_id: uuid.UUID | None = None, reason: str | None = None, expand_commodities: bool = False,
    strict: bool = False, commit: bool = True,
) -> MandiImportRun:
    """Import one file in a single transaction. Re-running it changes nothing."""

    source, licence = source.strip(), licence.strip()
    if not source or not licence or len(source) > 64 or len(licence) > 255 or (reference and len(reference) > 512):
        raise ImportFormatError("A source id and its licence or permission are required")
    if expand_commodities and source != "agmarknet-ogd":
        raise ImportFormatError("Commodity expansion requires the approved AGMARKNET source")
    try:
        reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
        missing = [name for name in REQUIRED_COLUMNS if name not in (reader.fieldnames or [])]
        rows = list(reader)
    except (UnicodeDecodeError, csv.Error) as error:
        raise ImportFormatError("The file is not a readable UTF-8 CSV") from error
    if missing:
        raise ImportFormatError(f"Missing columns: {', '.join(missing)}")
    if len(rows) > MAX_ROWS:
        raise ImportFormatError(f"More than {MAX_ROWS} rows")

    # Serialize concurrent imports of the same source across CLI processes. The
    # lock is transaction-scoped and prevents races in market and price upserts.
    await db.execute(select(func.pg_advisory_xact_lock(func.hashtext("mandi-import:" + source))))
    if expand_commodities:
        # Shared with the administrator category creation path.
        await db.execute(select(func.pg_advisory_xact_lock(func.hashtext("crop-category-admin"))))
    categories = list((await db.execute(select(CropCategory))).scalars().all())
    added = plan_market_commodities(rows, categories) if expand_commodities else []
    if added:
        db.add_all(added)
        categories.extend(added)
        await db.flush()
    by_name = {key.casefold(): item.id for item in categories for key in (item.slug, item.name)}
    run = MandiImportRun(
        id=uuid.uuid4(), source=source, licence=licence, reference=reference,
        checksum_sha256=hashlib.sha256(content).hexdigest(),
        inserted_count=0, updated_count=0, unchanged_count=0, rejected_count=0, rejections=[],
        added_commodities=[item.name for item in added],
    )
    db.add(run)
    await db.flush()
    rejections: list[dict] = []
    markets: dict[str, MandiMarket] = {}
    strict_identities = set()

    for number, raw in enumerate(rows, start=2):
        try:
            row = parse_row(raw)
            crop_id = by_name.get(row["commodity"])
            if crop_id is None:
                raise ValueError("unknown commodity")
            if strict:
                identity = (row["market_key"], crop_id, row["variety"], row["unit"], row["price_date"])
                if identity in strict_identities:
                    raise ValueError("duplicate resolved commodity identity")
                strict_identities.add(identity)
        except ValueError as error:
            if strict:
                raise ImportFormatError(f"Snapshot row {number} failed import validation") from None
            run.rejected_count += 1
            if len(rejections) < MAX_RECORDED_REJECTIONS:
                rejections.append({"line": number, "reason": str(error)})
            continue
        market = await _market(db, markets, source, row)
        existing = (
            await db.execute(
                select(MandiPrice).where(
                    MandiPrice.source == source,
                    MandiPrice.market_id == market.id,
                    MandiPrice.crop_id == crop_id,
                    MandiPrice.variety == row["variety"],
                    MandiPrice.unit == row["unit"],
                    MandiPrice.price_date == row["price_date"],
                )
            )
        ).scalar_one_or_none()
        prices = {name: row[name] for name in ("price_min", "price_modal", "price_max")}
        if existing is None:
            db.add(
                MandiPrice(
                    crop_id=crop_id, market_id=market.id, source=source, import_run_id=run.id,
                    state=market.state, district=market.district, mandi_name=market.name,
                    variety=row["variety"], unit=row["unit"], price_date=row["price_date"], **prices,
                )
            )
            await db.flush()
            run.inserted_count += 1
        elif any(getattr(existing, name) != value for name, value in prices.items()):
            for name, value in prices.items():
                setattr(existing, name, value)
            existing.import_run_id = run.id
            run.updated_count += 1
        else:
            run.unchanged_count += 1
        if run.latest_observation is None or row["price_date"] > run.latest_observation:
            run.latest_observation = row["price_date"]

    run.rejections = rejections
    run.finished_at = datetime.now(timezone.utc)
    if actor_id is not None:
        db.add(AdminAuditEvent(actor_id=actor_id, action="mandi_import", target_type="mandi_import_run", target_id=run.id, reason=reason or "Approved official export"))
    if commit:
        await db.commit()
    else:
        await db.flush()
    return run


async def _market(db: AsyncSession, cache: dict, source: str, row: dict) -> MandiMarket:
    key = row["market_key"]
    market = cache.get(key)
    if market is None:
        market = (
            await db.execute(
                select(MandiMarket).where(MandiMarket.source == source, MandiMarket.source_market_key == key)
            )
        ).scalar_one_or_none()
    if market is None:
        market = MandiMarket(
            id=uuid.uuid4(), source=source, source_market_key=key, name=row["market_name"],
            state=row["state"], district=row["district"],
        )
        db.add(market)
    if row["location"] is not None and market.location_source is None:
        latitude, longitude, location_source = row["location"]
        market.location = func.ST_SetSRID(func.ST_MakePoint(longitude, latitude), 4326)
        market.location_source = location_source
    await db.flush()
    cache[key] = market
    return market


async def _run(arguments: argparse.Namespace) -> None:
    content = Path(arguments.file).read_bytes()
    async with get_session_maker()() as session:
        run = await import_prices(
            session, content, source=arguments.source, licence=arguments.licence, reference=arguments.reference
        )
    print(
        f"inserted={run.inserted_count} updated={run.updated_count} unchanged={run.unchanged_count} "
        f"rejected={run.rejected_count} latest={run.latest_observation}"
    )
    for item in run.rejections:
        print(f"line {item['line']}: {item['reason']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Import approved mandi price data")
    parser.add_argument("--file", required=True, help="UTF-8 CSV with columns: " + ", ".join(REQUIRED_COLUMNS))
    parser.add_argument("--source", required=True, help="stable source id")
    parser.add_argument("--licence", required=True, help="licence or written permission for this data")
    parser.add_argument("--reference", help="download URL or file reference")
    asyncio.run(_run(parser.parse_args()))


if __name__ == "__main__":
    main()
