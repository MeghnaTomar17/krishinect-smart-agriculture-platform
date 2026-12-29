"""HTTPS transport for official OGD requests; never include request URLs in errors."""

import os
import shutil
import ssl
import subprocess
from email.utils import parsedate_to_datetime
from urllib.parse import urlencode

import httpx

ENDPOINT = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
RATE_HEADERS = ("RateLimit-Limit", "RateLimit-Remaining", "RateLimit-Reset",
                "X-RateLimit-Limit", "X-RateLimit-Remaining", "Retry-After")
MAX_PAGE_BYTES = 1024 * 1024
_META_SEPARATOR = b"\n__OGD_CURL_METADATA__\n"


class CurlTransportError(Exception):
    """A sanitized curl transport error (never contains stderr or URLs)."""


def client_options() -> dict:
    # Use the operating system/OpenSSL trust store on Windows and Linux. Do not
    # relax certificate, hostname or renegotiation checks to accommodate servers.
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.keylog_filename = None
    return {"verify": context, "follow_redirects": False,
            "timeout": httpx.Timeout(connect=15.0, read=60.0, write=15.0, pool=15.0)}


def curl_page(key: str, offset: int, limit: int) -> tuple[int, str, bytes, dict]:
    """One bounded GET via curl >= 7.84; secret enters stdin, never argv or files."""
    executable = shutil.which("curl.exe" if os.name == "nt" else "curl")
    if not executable:
        raise CurlTransportError("curl executable unavailable")
    if not key or len(key) > 4096 or offset < 0 or not 1 <= limit <= 500:
        raise CurlTransportError("Invalid bounded curl request configuration")
    query = urlencode({"api-key": key, "format": "json", "offset": offset, "limit": limit})
    config = f'url = "{ENDPOINT}?{query}"\n'.encode("ascii")
    # -q must be first to ignore any local curlrc (which might enable tracing,
    # redirects or insecure TLS). Only fixed non-secret options appear in argv.
    fields = ["%{http_code}", "%{content_type}", *(f"%header{{{h.lower()}}}" for h in RATE_HEADERS)]
    write_out = _META_SEPARATOR.decode("ascii") + "\n".join(fields) + "\n"
    args = [executable, "-q", "--config", "-", "--silent", "--proto", "=https",
            "--tlsv1.2", "--connect-timeout", "15", "--max-time", "75",
            "--max-filesize", str(MAX_PAGE_BYTES), "--header", "Accept: application/json",
            "--write-out", write_out]
    # Pass only platform, trust-store and proxy configuration; no unrelated
    # application secrets or TLS key-log environment enter the child process.
    allowed = {"PATH", "SYSTEMROOT", "WINDIR", "HOME", "USERPROFILE", "TEMP", "TMP", "TMPDIR", "APPDATA",
               "LOCALAPPDATA", "SSL_CERT_FILE", "SSL_CERT_DIR", "CURL_CA_BUNDLE", "HTTPS_PROXY",
               "HTTP_PROXY", "ALL_PROXY", "NO_PROXY", "LANG", "LC_ALL"}
    env = {k: v for k, v in os.environ.items() if k.upper() in allowed}
    try:
        with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, env=env, shell=False) as process:
            try:
                process.stdin.write(config)
                process.stdin.close()
                # Bound stdout ourselves as older Linux curl releases do not
                # enforce max-filesize for every transfer encoding.
                output = process.stdout.read(MAX_PAGE_BYTES + 4097)
                if len(output) > MAX_PAGE_BYTES + 4096:
                    raise CurlTransportError("curl response size limit exceeded")
                code = process.wait(timeout=5)
                if code != 0:
                    raise CurlTransportError(f"curl transfer failed (exit code {code})")
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=5)
    except (OSError, subprocess.SubprocessError):
        raise CurlTransportError("curl subprocess or timeout failure") from None
    content, separator, meta = output.rpartition(_META_SEPARATOR)
    fields = meta.decode("ascii", errors="replace").split("\n")
    if not separator or len(content) > MAX_PAGE_BYTES or len(fields) != 3 + len(RATE_HEADERS) or not fields[0].isdigit():
        raise CurlTransportError("Invalid curl response metadata (curl 7.84 or newer required)")
    headers = {name: value for name, value in zip(RATE_HEADERS, fields[2:]) if value.lstrip("-").isdigit()}
    retry = fields[2 + RATE_HEADERS.index("Retry-After")]
    if retry and "Retry-After" not in headers:
        try:
            headers["Retry-After"] = parsedate_to_datetime(retry).isoformat()
        except (ValueError, TypeError, OverflowError):
            headers["Retry-After"] = "unrecognized"
    return int(fields[0]), fields[1], content, headers


def safe_transport_error(error: BaseException) -> str:
    """Structural diagnostics only: exception text may contain a credentialed URL."""
    details = []
    pending = [error]
    seen = set()
    while pending and len(seen) < 12:
        current = pending.pop(0)
        if id(current) in seen:
            continue
        seen.add(id(current))
        parts = [type(current).__name__]
        for attr in ("errno", "winerror", "verify_code"):
            value = getattr(current, attr, None)
            if type(value) is int:
                parts.append(f"{attr}={value}")
        if isinstance(current, ssl.SSLError):
            for attr in ("library", "reason"):
                value = getattr(current, attr, None)
                if isinstance(value, str) and len(value) <= 80 and value.replace("_", "").isalnum():
                    parts.append(f"{attr}={value}")
        details.append(" ".join(parts))
        pending.extend(item for item in (current.__cause__, current.__context__) if item is not None)
    return " -> ".join(details)
