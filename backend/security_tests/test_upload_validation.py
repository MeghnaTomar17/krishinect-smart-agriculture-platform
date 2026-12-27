"""Security regression tests for listing image validation."""

import io
import os
import struct
import sys
import tempfile
import zlib

import pytest
from fastapi import HTTPException, UploadFile
from PIL import Image, PngImagePlugin

from app.core.config import get_settings
from app.utils.uploads import _decode_image, _read_bounded, save_listing_image
from security_tests.async_helpers import run_immediate

_SKIP_REAL_ASYNC_ON_MANAGED_WINDOWS = (
    sys.platform == "win32" and os.environ.get("KRISHINECT_ENABLE_WINDOWS_ASYNC_TESTS") != "1"
)


def _png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (4, 3), "green").save(buffer, format="PNG")
    return buffer.getvalue()


def test_image_decoder_accepts_valid_image_and_rejects_mime_spoof() -> None:
    image = _decode_image(_png_bytes(), "PNG")
    assert image.size == (4, 3)
    image.close()

    with pytest.raises(HTTPException) as raised:
        _decode_image(_png_bytes(), "JPEG")
    assert raised.value.status_code == 400
    assert "not a valid" in raised.value.detail


def test_image_decoder_drops_embedded_text_metadata() -> None:
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("Comment", "private upload metadata")
    buffer = io.BytesIO()
    Image.new("RGB", (4, 3), "green").save(buffer, format="PNG", pnginfo=metadata)

    image = _decode_image(buffer.getvalue(), "PNG")
    assert image.info == {}
    image.close()


def test_image_decoder_rejects_malformed_payload() -> None:
    with pytest.raises(HTTPException) as raised:
        _decode_image(b"<html>not an image</html>", "PNG")
    assert raised.value.status_code == 400


def test_image_decoder_rejects_oversized_dimensions_before_decode() -> None:
    ihdr = struct.pack(">IIBBBBB", 5000, 5000, 8, 2, 0, 0, 0)
    chunk = struct.pack(">I", len(ihdr)) + b"IHDR" + ihdr
    png_header = b"\x89PNG\r\n\x1a\n" + chunk + struct.pack(">I", zlib.crc32(b"IHDR" + ihdr))
    with pytest.raises(HTTPException) as raised:
        _decode_image(png_header, "PNG")
    assert raised.value.status_code == 400


@pytest.fixture
def oversized_upload():
    with tempfile.SpooledTemporaryFile() as spool:
        spool.write(b"x" * 40)
        spool.seek(0)
        yield UploadFile(filename="large.png", file=spool)


def test_upload_reader_stops_at_size_limit_without_loop(oversized_upload) -> None:
    with pytest.raises(HTTPException) as raised:
        run_immediate(_read_bounded(oversized_upload, max_bytes=32))
    assert raised.value.status_code == 413


@pytest.mark.asyncio
@pytest.mark.skipif(
    _SKIP_REAL_ASYNC_ON_MANAGED_WINDOWS,
    reason="Opt in only when Windows asyncio socket-pair initialization is supported",
)
async def test_upload_reader_stops_at_size_limit_with_event_loop(oversized_upload) -> None:
    with pytest.raises(HTTPException) as raised:
        await _read_bounded(oversized_upload, max_bytes=32)
    assert raised.value.status_code == 413


def test_upload_save_is_atomic_randomized_and_cleans_temp_file_on_failure(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "UPLOAD_DIR", str(tmp_path))

    from contextlib import contextmanager

    @contextmanager
    def make_upload():
        with tempfile.SpooledTemporaryFile() as spool:
            spool.write(_png_bytes())
            spool.seek(0)
            yield UploadFile(
                filename="../../untrusted-name.png",
                file=spool,
                headers={"content-type": "image/png"},
            )

    with make_upload() as upload:
        image_url = run_immediate(save_listing_image(upload))
    assert image_url.startswith("/uploads/listings/")
    stored_name = image_url.rsplit("/", 1)[1]
    assert stored_name.endswith(".png") and "untrusted-name" not in stored_name
    upload_dir = tmp_path / "listings"
    assert (upload_dir / stored_name).exists()
    assert list(upload_dir.iterdir()) == [upload_dir / stored_name]
    with Image.open(upload_dir / stored_name) as image:
        assert image.info == {}

    def fail_replace(_source, _destination) -> None:
        raise OSError("simulated atomic publish failure")

    monkeypatch.setattr("app.utils.uploads.os.replace", fail_replace)
    with pytest.raises(OSError, match="simulated atomic publish failure"):
        with make_upload() as upload:
            run_immediate(save_listing_image(upload))
    assert list(upload_dir.iterdir()) == [upload_dir / stored_name]
