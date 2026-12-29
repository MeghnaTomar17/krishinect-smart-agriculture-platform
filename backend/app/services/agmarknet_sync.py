"""Operator-controlled AGMARKNET sync, separate from any forecasting datasets.

Uses the official OGD export or its credentialed resource API when available.
Neither path runs automatically or invents market coordinates, grades or units.
"""

import argparse
import asyncio
import csv
import hashlib
import io
import json
import logging
import math
from collections import Counter
from datetime import datetime
from pathlib import Path

import httpx

from app.core.config import get_settings
from app.database.session import get_session_maker
from app.services.mandi_import import ImportFormatError, MAX_ROWS, UNITS, import_prices, parse_row
from app.services.ogd_transport import client_options, safe_transport_error

SOURCE = "agmarknet-ogd"
REFERENCE = "https://data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi"
LICENCE = "Government Open Data License - India (DMI / AGMARKNET)"
ENDPOINT = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
MAX_BYTES = 32_000_000
FIELDS = ("state", "district", "market", "commodity", "variety", "grade", "arrival_date", "min_price", "modal_price", "max_price")
OUTPUT = ("market_key", "market_name", "state", "district", "commodity", "variety", "price_date", "unit", "price_min", "price_modal", "price_max")
LOCATION_FIELDS = ("latitude", "longitude", "location_source")


def market_identity(row: dict) -> tuple[str, ...]:
    return tuple(row[k].strip().casefold() for k in ("state", "district", "market"))


def attach_locations(content: bytes, locations: bytes) -> bytes:
    """Join owner-verified coordinates by exact source market identity, never by proximity."""
    if len(locations) > MAX_BYTES:
        raise ImportFormatError("Location crosswalk exceeds 32 MB")
    try:
        reader = csv.DictReader(io.StringIO(locations.decode("utf-8-sig")))
        if not set(("state", "district", "market", *LOCATION_FIELDS)).issubset(reader.fieldnames or []):
            raise ImportFormatError("Location crosswalk requires state,district,market,latitude,longitude,location_source")
        crosswalk = {}
        for number, row in enumerate(reader, start=2):
            if number > MAX_ROWS + 1:
                raise ImportFormatError("Location crosswalk exceeds row limit")
            try:
                identity = market_identity(row)
                lat, lng = float(row["latitude"]), float(row["longitude"])
                provenance = row["location_source"].strip()
                if not all(identity) or not (math.isfinite(lat) and math.isfinite(lng) and -90 <= lat <= 90 and -180 <= lng <= 180) or not provenance or len(provenance) > 255:
                    raise ValueError
                value = (lat, lng, provenance)
                if identity in crosswalk and crosswalk[identity] != value:
                    raise ValueError
                crosswalk[identity] = value
            except (ValueError, TypeError, AttributeError):
                raise ImportFormatError(f"Invalid or conflicting location crosswalk row {number}") from None
    except (UnicodeError, csv.Error) as exc:
        raise ImportFormatError("Invalid UTF-8 location crosswalk") from exc
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=(*OUTPUT, *LOCATION_FIELDS))
    writer.writeheader()
    matched = set()
    for row in csv.DictReader(io.StringIO(content.decode("utf-8"))):
        identity = market_identity({**row, "market": row["market_name"]})
        if identity in crosswalk:
            row.update(zip(LOCATION_FIELDS, crosswalk[identity]))
            matched.add(identity)
        writer.writerow(row)
    if crosswalk.keys() - matched:
        raise ImportFormatError(f"{len(crosswalk.keys() - matched)} location identities have no exact match in the export")
    return stream.getvalue().encode("utf-8")


def normalize_header(name: str) -> str:
    normalized = "_".join(name.strip().casefold().split())
    # OGD's current CSV download encodes spaces in its three price headers.
    return {
        "min_x0020_price": "min_price",
        "modal_x0020_price": "modal_price",
        "max_x0020_price": "max_price",
    }.get(normalized, normalized)


def normalize_records(records: list[dict], unit: str) -> bytes:
    """Convert source rows to the platform import contract, without filling missing prices."""
    if unit not in UNITS or not records or len(records) > MAX_ROWS:
        raise ImportFormatError("Invalid unit or empty/oversized source export")
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=OUTPUT)
    writer.writeheader()
    seen: dict[tuple, tuple] = {}
    for raw in records:
        if not isinstance(raw, dict) or any(not isinstance(k, str) for k in raw):
            raise ImportFormatError("Invalid source record")
        row = {normalize_header(k): str(v).strip() if v is not None else "" for k, v in raw.items()}
        if len(row) != len(raw):
            raise ImportFormatError("Ambiguous duplicate AGMARKNET columns")
        if not set(FIELDS).issubset(row):
            raise ImportFormatError("Unexpected AGMARKNET columns; check the current export schema")
        # Grade is part of the series identity; retaining it avoids merging prices
        # for distinct grades in the existing variety-based storage contract.
        variety = row["variety"]
        if row["grade"]:
            variety += f" [grade: {row['grade']}]"
        day = row["arrival_date"]
        try:
            day = datetime.strptime(day, "%d/%m/%Y").date().isoformat()
        except ValueError:
            pass  # the existing validator accepts ISO dates, rejects others
        identity = market_identity(row)
        key = hashlib.sha256(json.dumps(identity, ensure_ascii=False).encode()).hexdigest()
        prices = tuple(row[k] for k in ("min_price", "modal_price", "max_price"))
        series = (key, row["commodity"].casefold(), variety, day)
        if series in seen and seen[series] != prices:
            raise ImportFormatError("Conflicting source rows for the same market/commodity/grade/date")
        seen[series] = prices
        writer.writerow(dict(zip(OUTPUT, (key, row["market"], row["state"], row["district"], row["commodity"], variety, day, unit, *prices))))
    return stream.getvalue().encode("utf-8")


def read_export(content: bytes, unit: str) -> bytes:
    if len(content) > MAX_BYTES:
        raise ImportFormatError("Source export exceeds 32 MB; use a narrower export")
    try:
        return normalize_records(list(csv.DictReader(io.StringIO(content.decode("utf-8-sig")))), unit)
    except (UnicodeError, csv.Error) as exc:
        raise ImportFormatError("Invalid UTF-8 CSV export") from exc


async def fetch_records(client: httpx.AsyncClient, api_key: str, *, limit: int, state: str | None = None) -> list[dict]:
    """Bounded page retrieval; fail before any writes on provider error or truncation."""
    if not 1 <= limit <= MAX_ROWS or not api_key:
        raise ImportFormatError("An API key and a bounded row limit are required")
    records: list[dict] = []
    while len(records) < limit:
        params = {"api-key": api_key, "format": "json", "offset": len(records), "limit": min(500, limit - len(records))}
        if state:
            params["filters[state]"] = state
        try:
            response = await client.get(ENDPOINT, params=params)
            response.raise_for_status()
            body = response.json()
            page = body["records"]
            total = int(body["total"])
            if not isinstance(page, list) or len(page) > params["limit"] or total < len(records) + len(page):
                raise ValueError("invalid pagination")
        except httpx.HTTPStatusError as exc:
            raise ImportFormatError(f"AGMARKNET API returned HTTP {exc.response.status_code}") from None
        except httpx.HTTPError as exc:
            raise ImportFormatError(f"AGMARKNET API unavailable (transport failure: {safe_transport_error(exc)})") from None
        except (ValueError, TypeError, KeyError):
            # Never expose an exception URL containing the secret query parameter.
            raise ImportFormatError("AGMARKNET API unavailable or returned an incompatible response") from None
        if total > limit:
            raise ImportFormatError("Source result exceeds limit; narrow the state or use an approved CSV export")
        records.extend(page)
        if len(records) == total:
            return records
        if not page:
            raise ImportFormatError("Source paging ended early")
    raise ImportFormatError("Source paging exceeded limit")


async def run(args: argparse.Namespace) -> None:
    if args.expand_commodities and (not args.file or args.prepare_only):
        raise ImportFormatError("Expansion requires an explicitly approved local CSV import, not API or preview mode")
    if args.file:
        path = Path(args.file)
        if path.stat().st_size > MAX_BYTES:
            raise ImportFormatError("Source export exceeds 32 MB")
        normalized = read_export(path.read_bytes(), args.unit)
    else:
        key = get_settings().MANDI_OGD_API_KEY
        if not key or not key.get_secret_value():
            raise ImportFormatError("Set MANDI_OGD_API_KEY, or use --file with the official export")
        async with httpx.AsyncClient(**client_options()) as client:
            records = await asyncio.wait_for(fetch_records(client, key.get_secret_value(), limit=args.limit, state=args.state), timeout=120)
        normalized = normalize_records(records, args.unit)
    if args.locations_file:
        path = Path(args.locations_file)
        if path.stat().st_size > MAX_BYTES:
            raise ImportFormatError("Location crosswalk exceeds 32 MB")
        normalized = attach_locations(normalized, path.read_bytes())
    if args.prepare_only:
        # This is a local schema preview, not an import or a DB taxonomy check.
        commodities = Counter()
        rejected = Counter()
        for row in csv.DictReader(io.StringIO(normalized.decode("utf-8"))):
            try:
                parsed = parse_row(row)
                commodities[parsed["commodity"]] += 1
            except ValueError as exc:
                rejected[str(exc)] += 1
        with Path(args.prepare_only).open("xb") as output:
            output.write(normalized)
        print(f"Prepared only: valid_schema={sum(commodities.values())} rejected_schema={sum(rejected.values())} sha256={hashlib.sha256(normalized).hexdigest()}")
        # Escape non-ASCII console text for Windows legacy code pages; the CSV
        # remains UTF-8 and retains the original source values.
        print("Commodity counts (taxonomy still checked on import):", json.dumps(commodities, sort_keys=True))
        print("Schema rejection counts:", json.dumps(rejected, sort_keys=True))
        return
    async with get_session_maker()() as db:
        result = await import_prices(db, normalized, source=SOURCE, licence=LICENCE, reference=REFERENCE, expand_commodities=args.expand_commodities)
    print(f"run_id={result.id} sha256={result.checksum_sha256} inserted={result.inserted_count} updated={result.updated_count} unchanged={result.unchanged_count} rejected={result.rejected_count} latest={result.latest_observation} commodities_added={len(result.added_commodities)}")
    for rejected in result.rejections:
        print(f"line {rejected['line']}: {rejected['reason']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Synchronize official AGMARKNET observations (not forecasts)")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--file", help="Official UTF-8 CSV export")
    source.add_argument("--api", action="store_true", help="Credentialed OGD resource API, if enabled by provider")
    parser.add_argument("--unit", choices=sorted(UNITS), required=True, help="Confirm price unit from the source metadata; never inferred")
    parser.add_argument("--state")
    parser.add_argument("--limit", type=int, default=5000)
    parser.add_argument("--locations-file", help="Optional owner-verified UTF-8 market coordinate crosswalk")
    parser.add_argument("--prepare-only", metavar="OUTPUT_CSV", help="Write normalized CSV and schema preview without touching the database (new file only)")
    parser.add_argument("--expand-commodities", action="store_true", help="Approve exact new source commodity names as mandi-only categories for this local CSV import")
    args = parser.parse_args()
    if args.api:
        # HTTPX INFO logs include the query string (OGD requires the key there).
        # This is a CLI-only setting, not a change to application logging policy.
        logging.getLogger("httpx").disabled = True
        logging.getLogger("httpcore").disabled = True
    try:
        asyncio.run(run(args))
    except (ImportFormatError, asyncio.TimeoutError, OSError) as exc:
        parser.exit(1, f"Sync failed: {exc or 'provider timed out'}\n")


if __name__ == "__main__":
    main()
