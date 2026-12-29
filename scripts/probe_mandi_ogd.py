"""Read-only, bounded OGD feasibility probe. No database access."""

import json
import logging
import os
import ssl
import sys
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

import httpx

BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND))
from app.services.ogd_transport import (
    ENDPOINT, MAX_PAGE_BYTES, RATE_HEADERS, CurlTransportError, client_options, curl_page, safe_transport_error,
)
PAGE_SIZES = (2, 50, 500)
MAX_BYTES = MAX_PAGE_BYTES
FIELDS = ("state", "district", "market", "commodity", "variety", "grade", "arrival_date",
          "min_price", "modal_price", "max_price")


class ProbeError(Exception):
    pass


class FirstPageReadTimeout(ProbeError):
    pass


def fetch_page(client, key, offset, page_size):
    params = {"api-key": key, "format": "json", "offset": offset, "limit": page_size}
    try:
        with client.stream("GET", ENDPOINT, params=params, headers={"Accept": "application/json"}) as response:
            if response.status_code != 200:
                raise ProbeError(f"Provider returned HTTP {response.status_code}; no further requests attempted")
            if response.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
                raise ProbeError("Provider did not return application/json")
            content = bytearray()
            for chunk in response.iter_bytes(chunk_size=65536):
                content.extend(chunk)
                if len(content) > MAX_BYTES:
                    raise ProbeError("Response size limit exceeded")
            limits = {name: response.headers[name] for name in RATE_HEADERS
                      if (response.headers.get(name) or "").lstrip("-").isdigit()}
    except httpx.ReadTimeout as exc:
        error = FirstPageReadTimeout if offset == 0 else ProbeError
        raise error(f"Provider transport failure: {safe_transport_error(exc)}") from None
    except (httpx.HTTPError, OSError) as exc:
        raise ProbeError(f"Provider transport failure: {safe_transport_error(exc)}") from None
    return parse_page(content, limits, offset, page_size)


def fetch_curl_page(key, offset, page_size):
    try:
        status, content_type, content, limits = curl_page(key, offset, page_size)
    except CurlTransportError as exc:
        raise ProbeError(str(exc)) from None
    if status != 200:
        raise ProbeError(f"Provider returned HTTP {status}; no further requests attempted")
    if content_type.split(";")[0].strip().lower() != "application/json":
        raise ProbeError("Provider did not return application/json")
    return parse_page(content, limits, offset, page_size)


def parse_page(content, limits, offset, page_size):
    try:
        body = json.loads(content)
        rows = body["records"]
        total = int(body["total"])
        if body.get("status") != "ok" or not isinstance(rows, list) or not 0 < len(rows) <= page_size or total < offset + len(rows):
            raise ValueError
        if "count" in body and int(body["count"]) != len(rows):
            raise ValueError
        if "offset" in body and int(body["offset"]) != offset:
            raise ValueError
        updated = body.get("updated_date")
        if updated is not None:
            updated = datetime.fromisoformat(updated.replace("Z", "+00:00")).isoformat()
        return rows, total, limits, updated
    except (ValueError, TypeError, KeyError, AttributeError):
        raise ProbeError("Empty or incompatible OGD pagination/JSON response") from None


def summarize(rows):
    dates = []
    identities = set()
    columns = set()
    for row in rows:
        if not isinstance(row, dict) or not set(FIELDS).issubset(row):
            raise ProbeError("Returned schema does not match the expected AGMARKNET fields")
        columns.update(row)
        try:
            if not all(isinstance(row[k], str) and row[k].strip() for k in FIELDS[:5]):
                raise ValueError
            day = str(row["arrival_date"])
            try:
                observed = datetime.strptime(day, "%d/%m/%Y").date()
            except ValueError:
                observed = date.fromisoformat(day)
            prices = [Decimal(str(row[k])) for k in FIELDS[-3:]]
            if not all(p.is_finite() and 0 <= p < Decimal("10000000000") for p in prices):
                raise ValueError
            if not prices[0] <= prices[1] <= prices[2]:
                raise ValueError
            dates.append(observed.isoformat())
            identities.add(tuple(str(row[k]).strip().casefold() for k in FIELDS[:6]) + (dates[-1],))
        except (InvalidOperation, TypeError, ValueError):
            raise ProbeError("Sample has an invalid market identity, observation date or price tuple") from None
    return {
        "sample_rows": len(rows), "distinct_sample_identities": len(identities),
        "columns": sorted(columns), "earliest_sample_observation": min(dates),
        "latest_sample_observation": max(dates),
        "representative_record": {field: rows[0][field] for field in FIELDS},
    }


def collect_pages(fetch, key, transport):
    collected, pages, rate_limits = [], [], []
    total = updated = None
    for size in PAGE_SIZES:
        offset = len(collected)
        rows, reported, limits, timestamp = fetch(key, offset, size)
        if total is not None and (reported != total or timestamp != updated):
            raise ProbeError("Provider total or update timestamp changed between pages")
        total, updated = reported, timestamp
        if len(rows) != min(size, total - offset):
            raise ProbeError(f"Provider returned an incomplete page at offset {offset}")
        pages.append({"offset": offset, "requested_limit": size, **summarize(rows)})
        rate_limits.append(limits)
        collected.extend(rows)
        if len(collected) == total and size != PAGE_SIZES[-1]:
            raise ProbeError("Too few records to verify every requested page size")
    combined = summarize(collected)
    if combined["distinct_sample_identities"] != combined["sample_rows"]:
        raise ProbeError("Sample contains overlapping or duplicate market/commodity/grade/date identities")
    return {"status": "bounded_sample_pass", "transport": transport, "total_reported": total,
            "resource_updated_date": updated, "sample_rows": len(collected),
            "pages": pages, "rate_limit_headers": rate_limits,
            "scope": "Three bounded pages only; -1 does not establish an unlimited quota."}


def main():
    # Existing settings loader resolves .env relative to the backend. Change cwd
    # only in this process; never modify or print any environment configuration.
    os.chdir(BACKEND)
    from app.core.config import get_settings

    configured = get_settings().MANDI_OGD_API_KEY
    key = configured.get_secret_value().strip() if configured else ""
    if not key:
        raise ProbeError("MANDI_OGD_API_KEY is not configured in backend settings")
    # Dedicated probe process: never emit library request/response logs.
    logging.disable(logging.CRITICAL)
    options = client_options()
    context = options["verify"]
    print(json.dumps({"key_configured": True, "python": sys.version.split()[0],
                      "httpx": httpx.__version__, "openssl": ssl.OPENSSL_VERSION,
                      "certificate_validation": context.verify_mode == ssl.CERT_REQUIRED,
                      "hostname_validation": context.check_hostname,
                      "minimum_tls": context.minimum_version.name, "httpx_read_timeout_seconds": 60,
                      "proxy_environment_present": any(os.environ.get(k) for k in (
                          "HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy"))}), flush=True)
    try:
        with httpx.Client(**options) as client:
            result = collect_pages(lambda k, o, s: fetch_page(client, k, o, s), key, "httpx")
    except FirstPageReadTimeout as exc:
        # Only one comparison after a first-page read timeout. No fallback for
        # TLS certificate errors, HTTP errors, malformed data, or later pages.
        print(json.dumps({"httpx_first_page": str(exc), "next": "single curl comparison"}), flush=True)
        result = collect_pages(fetch_curl_page, key, "curl")
    # Defensive redaction even if a provider unexpectedly reflects the query secret.
    print(json.dumps(result, ensure_ascii=True).replace(key, "[REDACTED]"))


if __name__ == "__main__":
    try:
        main()
    except ProbeError as exc:
        raise SystemExit(str(exc)) from None
    except Exception:
        # A raw exception could include the credentialed request URL.
        raise SystemExit("Unexpected probe failure; no database operations performed") from None
