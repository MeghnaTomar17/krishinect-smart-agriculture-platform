"""Bounded India API snapshot qualification. No database or implicit provider fallback."""
import argparse
import asyncio
import csv
import io
import json
import re
import time
from datetime import date, datetime, timezone
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import httpx

from app.services.agmarknet_sync import normalize_records, normalize_header
from app.services.mandi_import import parse_row
from app.services.ogd_transport import client_options, safe_transport_error, MAX_PAGE_BYTES

BASE = "https://api.dharun.dev"
PAGE = 1000
SECONDS = 1800


class IndiaFailure(ValueError):
    def __init__(self, message, retry_after=0):
        super().__init__(message)
        self.retry_after = retry_after


def transport(path, params):
    try:
        with httpx.Client(**client_options()) as client:
            with client.stream("GET", BASE + path, params=params, headers={"Accept": "application/json"}) as response:
                data = bytearray()
                for chunk in response.iter_bytes(chunk_size=65536):
                    data.extend(chunk)
                    if len(data) > MAX_PAGE_BYTES:
                        raise IndiaFailure("India API response exceeded byte budget")
                return response.status_code, response.headers.get("Content-Type", ""), data, response.headers
    except (httpx.HTTPError, OSError) as exc:
        raise IndiaFailure("India API transport failure: " + safe_transport_error(exc)) from None


def name(value):
    if not isinstance(value, str) or not value.strip():
        raise IndiaFailure("India API missing geographic identity")
    return value.strip().casefold()


ALIASES = {"keralam": "kerala", "chattisgarh": "chhattisgarh", "nct of delhi": "delhi",
           "pondicherry": "puducherry", "orissa": "odisha", "uttaranchal": "uttarakhand",
           "jammu & kashmir": "jammu and kashmir", "andaman and nicobar": "andaman and nicobar islands"}


def state_name(value):
    label = name(value)
    return ALIASES.get(label, label)


def observation(raw):
    if not isinstance(raw, dict):
        raise IndiaFailure("India API invalid record")
    row = {normalize_header(k): v for k, v in raw.items()}
    if len(row) != len(raw) or ("date" in row and "arrival_date" in row):
        raise IndiaFailure("India API ambiguous record schema")
    if "unit" in row and str(row["unit"]).strip().casefold() not in {"quintal", "inr/quintal", "inr per quintal", "rs/quintal"}:
        raise IndiaFailure("India API unexpected price unit")
    if "date" in row:
        row["arrival_date"] = row.pop("date")
    try:
        day = str(row["arrival_date"])
        try:
            day = date.fromisoformat(day)
        except ValueError:
            day = datetime.strptime(day, "%d/%m/%Y").date()
        row["arrival_date"] = day.isoformat()
        data = normalize_records([row], "quintal")
        parsed = parse_row(next(csv.DictReader(io.StringIO(data.decode()))))
        if not parsed["district"]:
            raise ValueError
        identity = tuple(parsed[k] for k in ("market_key", "commodity", "variety", "unit", "price_date"))
        return identity, row
    except (ValueError, KeyError, TypeError, AttributeError):
        raise IndiaFailure("India API invalid observation schema or price") from None


def source_metadata(meta):
    try:
        src = meta["source"]
        fields = tuple(src[k] for k in ("url", "licence", "attribution", "version", "retrieved"))
        if any(not isinstance(v, str) or not v.strip() or len(v) > 255 or any(ord(c) < 32 for c in v) for v in fields):
            raise ValueError
        url, licence, attribution, version, retrieved = fields
        uri = urlsplit(url)
        if (uri.scheme != "https" or uri.hostname not in {"data.gov.in", "www.data.gov.in", "api.data.gov.in"}
                or uri.username or uri.password or uri.query or uri.fragment):
            raise ValueError
        if "government open data" not in licence.casefold() or "india" not in licence.casefold():
            raise ValueError
        if "agmarknet" not in attribution.casefold() and "agmarknet" not in str(src.get("name", "")).casefold():
            raise ValueError
        stamp = datetime.fromisoformat(retrieved.replace("Z", "+00:00"))
        if stamp.tzinfo is None or not re.fullmatch(r"[a-zA-Z0-9._:-]{1,128}", version):
            raise ValueError
        return fields, stamp
    except (ValueError, TypeError, KeyError, AttributeError):
        raise IndiaFailure("India API source provenance/version metadata invalid") from None


def merge(target, child):
    if target.keys() & child.keys():
        raise IndiaFailure("India API overlapping or duplicate partitions")
    target.update(child)


def verify_partition(parent, total, children):
    if len(children) != total or any(children.get(k) != v for k, v in parent.items()):
        raise IndiaFailure("India API partition count or parent records did not reconcile")


async def snapshot(settings, *, fetch=transport, sleep=asyncio.sleep, diagnostics=None, geography_hints=()):
    evidence = diagnostics if diagnostics is not None else {}
    evidence.update(requests=0, rate_headers=[], partitions={"state": 0, "district": 0, "market": 0, "commodity": 0},
                    reconciliation=[], recovery_overlaps=0, partition_reads=[])
    started = time.monotonic()
    quota = None
    provenance = None
    day = None
    max_rows = settings.MANDI_SYNC_MAX_ROWS
    deadline = getattr(settings, "MANDI_INDIA_API_TIMEOUT_SECONDS", SECONDS)
    hints = {}
    for state, district in geography_hints:
        hints.setdefault(state_name(state), {}).setdefault(state, set()).add(district)
    evidence["historical_geography_hint_count"] = sum(len(ds) for names in hints.values() for ds in names.values())

    async def request(path, params):
        nonlocal quota
        if evidence["requests"] >= settings.MANDI_INDIA_API_MAX_REQUESTS:
            raise IndiaFailure("India API request budget exceeded")
        if quota == 0:
            raise IndiaFailure("India API reported exhausted quota", 86400)
        if evidence["requests"]:
            await sleep(settings.MANDI_INDIA_API_DELAY_SECONDS)
        if time.monotonic() - started >= deadline:
            raise IndiaFailure("India API time budget exceeded")
        evidence["requests"] += 1
        evidence["last_request"] = {"path": path, "filters": dict(params)}
        status, kind, body, headers = await asyncio.to_thread(fetch, path, params)
        if status == 429 or headers.get("Retry-After"):
            # Conservatively stop until at least the next day. Longer Retry-After is honored.
            from email.utils import parsedate_to_datetime
            raw = headers.get("Retry-After", "0")
            try:
                retry = int(raw) if raw.isdigit() else int((parsedate_to_datetime(raw) - datetime.now(timezone.utc)).total_seconds())
            except (ValueError, TypeError, OverflowError):
                retry = 86400
            raise IndiaFailure("India API rate restriction; no further requests", max(86400, retry))
        if status != 200 or kind.split(";")[0].strip().lower() != "application/json":
            raise IndiaFailure(f"India API rejected request or returned non-JSON (HTTP {status})", 86400 if status in (401, 403) else 0)
        try:
            h = {k.lower(): v for k, v in headers.items()}
            limit, quota = int(h["ratelimit-limit"]), int(h["ratelimit-remaining"])
            if not 0 <= quota <= limit or limit <= 0:
                raise ValueError
            entry = {"limit": limit, "remaining": quota}
            for key in ("ratelimit-reset", "ratelimit-cost"):
                if key in h and str(h[key]).isdigit():
                    entry[key] = int(h[key])
            evidence["rate_headers"].append(entry)
            parsed = json.loads(body)
            if "error" in parsed or not isinstance(parsed["data"], list) or not isinstance(parsed["meta"], dict):
                raise ValueError
            return parsed["data"], parsed["meta"]
        except (ValueError, TypeError, KeyError):
            raise IndiaFailure("India API invalid envelope or missing/invalid finite rate headers") from None

    async def page(filters, *, latest=False, expected_state=None, district=None, market=None, commodity=None):
        nonlocal provenance, day
        raw, meta = await request("/v1/mandi", {"limit": PAGE, **({} if latest else {"date": day}), **filters})
        source, stamp = source_metadata(meta)
        if provenance is None:
            provenance = source
        elif provenance != source:
            raise IndiaFailure("India API source version or retrieval metadata changed")
        total = meta.get("total")
        if type(total) is not int or not 0 <= total <= max_rows or len(raw) != min(PAGE, total):
            raise IndiaFailure("India API filtered total or response completeness invalid")
        evidence["partition_reads"].append({"filters": dict(filters), "reported": total, "received": len(raw)})
        result = {}
        for record in raw:
            key, row = observation(record)
            if day is None:
                day = row["arrival_date"]
                age = (datetime.now(ZoneInfo("Asia/Kolkata")).date() - date.fromisoformat(day)).days
                if not 0 <= age <= 30:
                    raise IndiaFailure("India API latest observation date outside supported range")
            if (row["arrival_date"] != day or (expected_state and state_name(row["state"]) != expected_state)
                    or (district and name(row["district"]) != name(district))
                    or (market and name(row["market"]) != name(market))
                    or (commodity and name(row["commodity"]) != name(commodity))):
                raise IndiaFailure("India API filter returned wrong date or geographic identity")
            merge(result, {key: row})
        return result, total, stamp

    async def catalogue(path, params):
        data, meta = await request(path, params)
        if type(meta.get("total")) is not int or meta["total"] != len(data) or not data:
            raise IndiaFailure("India API geographic catalogue incomplete")
        return data

    def record_reconciliation(scope, parent, total, children, *, incomplete_ok=False):
        missing = sum(k not in children for k in parent)
        changed = sum(k in children and children[k] != v for k, v in parent.items())
        entry = {"scope": scope, "expected": total, "recovered": len(children),
                 "missing_parent_records": missing, "changed_parent_records": changed}
        evidence["reconciliation"].append(entry)
        if changed or len(children) > total or (len(children) == total and missing):
            raise IndiaFailure("India API partition count or parent records did not reconcile")
        if not incomplete_ok:
            verify_partition(parent, total, children)

    def merge_recovery(target, child):
        # Geographic and commodity partitions intentionally cross-cut. Count the
        # overlap and prove every repeated identity has exactly the same row.
        overlaps = target.keys() & child.keys()
        if any(target[k] != child[k] for k in overlaps):
            raise IndiaFailure("India API conflicting geographic/commodity recovery records")
        evidence["recovery_overlaps"] += len(overlaps)
        target.update(child)

    async def district_partition(parent, total, state_filter, expected_state, district, commodity=None):
        result = {}
        markets = sorted({row["market"] for row in parent.values()}, key=lambda x: (-len(x), x))
        for market in markets:
            evidence["partitions"]["market"] += 1
            filters = {"state": state_filter, "district": district, "market": market}
            if commodity:
                filters["commodity"] = commodity
            child, n, _ = await page(filters, expected_state=expected_state, district=district,
                                     market=market, commodity=commodity)
            if n > PAGE:
                raise IndiaFailure("India API market exceeds response cap")
            merge(result, child)
        record_reconciliation({"state": state_filter, "district": district, "commodity": commodity}, parent, total, result)
        return result

    async def geographic_partition(parent, total, state_filter, expected_state, *, commodity=None, extra_districts=()):
        result, queried = {}, set()
        # These are reporting names, not administrative LGD labels. The latter
        # are not guaranteed to match current price records.
        observed_districts = {row["district"] for row in parent.values()}
        # Preserve exact current reporting labels before trying historical hints.
        district_names = sorted(observed_districts) + sorted(set(extra_districts) - observed_districts)
        for district in district_names:
            label = name(district)
            if label in queried:
                continue
            queried.add(label)
            evidence["partitions"]["district"] += 1
            filters = {"state": state_filter, "district": district}
            if commodity:
                filters["commodity"] = commodity
            child, n, _ = await page(filters, expected_state=expected_state, district=district, commodity=commodity)
            if n > PAGE:
                child = await district_partition(child, n, state_filter, expected_state, district, commodity)
            merge(result, child)
            if len(result) >= total:
                break
        record_reconciliation({"state": state_filter, "commodity": commodity, "stage": "geographic"},
                              parent, total, result, incomplete_ok=True)
        return result

    async def state_partition(parent, total, state_filter, expected_state):
        extra = {district for ds in hints.get(expected_state, {}).values() for district in ds}
        result = await geographic_partition(parent, total, state_filter, expected_state, extra_districts=extra)
        if len(result) == total:
            return result
        # An LGD catalogue is not an exhaustive catalogue of AGMARKNET's source
        # district spellings. Discover the state's reported commodity names via
        # the latest-day endpoint instead, and retrieve exact commodity slices.
        summary, meta = await request("/v1/mandi/commodities", {"state": state_filter})
        if source_metadata(meta)[0] != provenance:
            raise IndiaFailure("India API state commodity summary version changed")
        if not summary or ("total" in meta and meta["total"] != len(summary)):
            raise IndiaFailure("India API state commodity summary incomplete")
        commodities = {}
        for entry in summary:
            if not isinstance(entry, dict):
                raise IndiaFailure("India API state commodity summary invalid")
            label = entry.get("commodity", entry.get("name"))
            key = name(label)
            if key in commodities:
                raise IndiaFailure("India API duplicate commodity catalogue identity")
            commodities[key] = label
        observed = {name(row["commodity"]) for row in parent.values()} | {name(row["commodity"]) for row in result.values()}
        if observed - commodities.keys():
            raise IndiaFailure("India API state commodity summary omitted observed identities")
        # Prioritize commodities missing entirely in the recovered geographic
        # union. Other slices are checked only while a count deficit remains.
        observed_counts = {}
        for row in result.values():
            key = name(row["commodity"])
            observed_counts[key] = observed_counts.get(key, 0) + 1
        # Large observed commodities tend to reveal missing reporting districts.
        ordered = sorted(commodities, key=lambda key: (-observed_counts.get(key, 0), key))
        overflow = []
        for key in ordered:
            label = commodities[key]
            evidence["partitions"]["commodity"] += 1
            child, n, _ = await page({"state": state_filter, "commodity": label},
                                     expected_state=expected_state, commodity=label)
            if n > PAGE:
                overflow.append((label, child, n))
                continue
            merge_recovery(result, child)
            record_reconciliation({"state": state_filter, "commodity": label, "stage": "recovery"},
                                  parent, total, result, incomplete_ok=True)
            if len(result) == total:
                return result
        # Only subdivide remaining large commodities if smaller slices could
        # not close the state's count deficit. Keep the same request budget.
        for label, child, n in overflow:
            extra = {row["district"] for row in result.values() if name(row["commodity"]) == name(label)}
            partition = await geographic_partition(child, n, state_filter, expected_state,
                                                    commodity=label, extra_districts=extra)
            record_reconciliation({"state": state_filter, "commodity": label}, child, n, partition)
            merge_recovery(result, partition)
            record_reconciliation({"state": state_filter, "commodity": label, "stage": "overflow_recovery"},
                                  parent, total, result, incomplete_ok=True)
            if len(result) == total:
                return result
        record_reconciliation({"state": state_filter, "stage": "final"}, parent, total, result)
        return result

    anchor, total, stamp = await page({}, latest=True)
    if not total or day is None:
        raise IndiaFailure("India API latest dataset empty")
    evidence.update(observation_date=day, reported_total=total, version=provenance[3], retrieved=provenance[4])
    summary, summary_meta = await request("/v1/mandi/commodities", {})
    if "source" in summary_meta and source_metadata(summary_meta)[0] != provenance:
        raise IndiaFailure("India API latest reporting summary version changed")
    if not summary:
        raise IndiaFailure("India API latest commodity reporting summary empty")
    evidence["reported_commodity_entries"] = len(summary)
    if total <= PAGE:
        result = anchor
    else:
        states = await catalogue("/v1/states", {})
        if len(states) != 36 or len({state_name(s["name"]) for s in states}) != 36:
            raise IndiaFailure("India API state catalogue does not cover 36 distinct states/UTs")
        result = {}
        for state in states:
            label = state["name"]
            expected = state_name(label)
            state_result = {}
            # Catalogue spellings may have zero matches for AGMARKNET names.
            # Query exact previously observed aliases, plus current anchor labels.
            observed_labels = {r["state"] for r in anchor.values() if state_name(r["state"]) == expected}
            candidates = sorted(set(hints.get(expected, {})) | observed_labels | {label})
            for state_filter in candidates:
                evidence["partitions"]["state"] += 1
                child, n, _ = await page({"state": state_filter}, expected_state=expected)
                if n > PAGE:
                    child = await state_partition(child, n, state_filter, expected)
                merge_recovery(state_result, child)
            merge(result, state_result)
        record_reconciliation({"scope": "national"}, anchor, total, result)
    closing, closing_total, _ = await page({})
    if closing_total != total or closing != anchor:
        raise IndiaFailure("India API closing anchor changed")
    if time.monotonic() - started > deadline:
        raise IndiaFailure("India API time budget exceeded")
    content = normalize_records(list(result.values()), "quintal")
    if len(content) > 32_000_000:
        raise IndiaFailure("India API normalized snapshot byte budget exceeded")
    evidence.update(distinct_records=len(result), states=len({state_name(r["state"]) for r in result.values()}),
                    districts=len({(state_name(r["state"]), name(r["district"])) for r in result.values()}),
                    elapsed_seconds=round(time.monotonic() - started, 2))
    return content, total, stamp, provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qualify", action="store_true", required=True)
    parser.parse_args()
    from app.core.config import get_settings
    evidence = {}
    try:
        asyncio.run(snapshot(get_settings(), diagnostics=evidence))
    except IndiaFailure as exc:
        print(json.dumps({"status": "failed", "reason": str(exc), **evidence}))
        raise SystemExit(1)
    print(json.dumps({"status": "complete_snapshot_pass", **evidence}))


if __name__ == "__main__":
    main()
