"""Offline OGD transport/probe checks. No provider or database connections."""

import importlib.util
import io
import json
import ssl
from pathlib import Path

import httpx
import pytest

from app.services.ogd_transport import client_options, safe_transport_error
from app.services import ogd_transport


def load_probe():
    path = Path(__file__).resolve().parents[2] / "scripts" / "probe_mandi_ogd.py"
    spec = importlib.util.spec_from_file_location("mandi_probe", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_transport_keeps_tls_verification():
    options = client_options()
    context = options["verify"]
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname
    assert context.minimum_version >= ssl.TLSVersion.TLSv1_2
    assert context.keylog_filename is None
    assert not options["follow_redirects"]
    assert options["timeout"].read == 60 and options["timeout"].connect == 15


def test_diagnostic_never_discloses_request_url():
    key = "fake-secret-key-for-test"
    error = httpx.ConnectError(f"https://api.data.gov.in/?api-key={key}")
    error.__cause__ = ssl.SSLError(1, f"credential {key}")
    result = safe_transport_error(error)
    assert "ConnectError" in result and "SSLError" in result and "errno=1" in result
    assert key not in result and "https://" not in result


@pytest.mark.parametrize("size,offset", [(2, 0), (50, 2), (500, 52)])
def test_probe_page_sizes_and_rate_limit_evidence(size, offset):
    probe = load_probe()

    def handler(request):
        assert request.url.params["limit"] == str(size)
        assert request.url.params["offset"] == str(offset)
        records = [{"market": f"market-{i}"} for i in range(offset, offset + size)]
        return httpx.Response(200, json={"status": "ok", "records": records, "total": 5073,
                                        "count": size, "offset": offset, "updated_date": "2026-12-29T08:00:43Z"},
                              headers={"X-RateLimit-Limit": "-1"})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        rows, total, rate, updated = probe.fetch_page(client, "fake-test-key", offset, size)
    assert len(rows) == size and total == 5073
    assert rate == {"X-RateLimit-Limit": "-1"}
    assert updated == "2026-12-29T08:00:43+00:00"


def test_probe_http_error_is_sanitized():
    probe = load_probe()
    with httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(429))) as client:
        with pytest.raises(probe.ProbeError, match="HTTP 429") as error:
            probe.fetch_page(client, "fake-test-key", 0, 2)
    assert "fake-test-key" not in str(error.value)


def test_curl_uses_stdin_only_and_parses_safe_metadata(monkeypatch):
    key = "fake-secret-key-for-test"
    monkeypatch.setenv("MANDI_OGD_API_KEY", key)
    monkeypatch.setenv("SSLKEYLOGFILE", "fake-path")
    monkeypatch.setattr(ogd_transport.shutil, "which", lambda _: "mock-curl")
    seen = {}

    class Input(io.BytesIO):
        def close(self):
            seen["config"] = self.getvalue()
            super().close()

    class Process:
        def __init__(self, args, **kwargs):
            seen["args"] = args
            seen["kwargs"] = kwargs
            self.stdin = Input()
            self.stdout = io.BytesIO(b'{"records":[]}' + ogd_transport._META_SEPARATOR
                                     + b"200\napplication/json\n\n\n\n-1\n\n\n")

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def wait(self, timeout):
            return 0

        def poll(self):
            return 0

    monkeypatch.setattr(ogd_transport.subprocess, "Popen", Process)
    status, content_type, content, headers = ogd_transport.curl_page(key, 0, 2)
    assert status == 200 and content_type == "application/json" and json.loads(content) == {"records": []}
    assert headers == {"X-RateLimit-Limit": "-1"}
    assert key.encode() in seen["config"] and key not in " ".join(seen["args"])
    assert "MANDI_OGD_API_KEY" not in seen["kwargs"]["env"]
    assert "SSLKEYLOGFILE" not in seen["kwargs"]["env"]
    assert seen["args"][1:4] == ["-q", "--config", "-"]
    assert "--insecure" not in seen["args"] and "--location" not in seen["args"]
    assert not seen["kwargs"]["shell"]


@pytest.mark.parametrize("offset,first", [(0, True), (2, False)])
def test_only_first_page_read_timeout_permits_comparison(offset, first):
    probe = load_probe()

    def handler(request):
        raise httpx.ReadTimeout("fake-secret-key-for-test", request=request)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(probe.ProbeError) as error:
            probe.fetch_page(client, "fake-secret-key-for-test", offset, 2)
    assert isinstance(error.value, probe.FirstPageReadTimeout) == first
    assert "fake-secret-key-for-test" not in str(error.value)


def test_curl_page_uses_same_response_validation(monkeypatch):
    probe = load_probe()
    payload = {"status": "ok", "records": [{"market": "fixture"}], "total": 10,
               "count": 1, "offset": 0, "updated_date": "2026-12-29T08:00:43Z"}
    monkeypatch.setattr(probe, "curl_page", lambda *args: (200, "application/json", json.dumps(payload).encode(), {}))
    assert probe.fetch_curl_page("test-key", 0, 2)[1] == 10
    payload["offset"] = 1
    with pytest.raises(probe.ProbeError, match="pagination"):
        probe.fetch_curl_page("test-key", 0, 2)
