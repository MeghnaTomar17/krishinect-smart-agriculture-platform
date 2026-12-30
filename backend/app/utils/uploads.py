"""Validated, bounded image upload handling for marketplace listings."""

import io
import os
import tempfile
import uuid
import warnings
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import get_settings

_MIME_FORMATS = {
    "image/jpeg": ("JPEG", ".jpg"),
    "image/png": ("PNG", ".png"),
    "image/webp": ("WEBP", ".webp"),
}
_MAX_IMAGE_PIXELS = 20_000_000
_CHUNK_SIZE = 64 * 1024


def ensure_upload_dir() -> Path:
    settings = get_settings()
    upload_dir = Path(settings.UPLOAD_DIR) / "listings"
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir


def has_stored_listing_image(image_url: str) -> bool:
    """Return true only for an existing direct child of the listing upload directory."""
    prefix = "/uploads/listings/"
    if not image_url.startswith(prefix):
        return False
    filename = image_url[len(prefix):]
    if (
        not filename
        or "/" in filename
        or "\\" in filename
        or Path(filename).suffix.lower() not in {".jpg", ".png", ".webp"}
    ):
        return False

    root = (Path(get_settings().UPLOAD_DIR) / "listings").resolve()
    candidate = root / filename
    resolved = candidate.resolve()
    return resolved.parent == root and resolved.is_file()


async def _read_bounded(file: UploadFile, max_bytes: int) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while chunk := await file.read(_CHUNK_SIZE):
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="Image exceeds the configured upload size limit",
            )
        chunks.append(chunk)
    return b"".join(chunks)


def _decode_image(content: bytes, expected_format: str) -> Image.Image:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(content), formats=[expected_format]) as image:
                if image.format != expected_format:
                    raise ValueError("Image type does not match its content")
                if image.width * image.height > _MAX_IMAGE_PIXELS:
                    raise ValueError("Image dimensions exceed the allowed limit")
                if getattr(image, "n_frames", 1) != 1:
                    raise ValueError("Animated images are not supported")
                image.verify()

            with Image.open(io.BytesIO(content), formats=[expected_format]) as image:
                if image.width * image.height > _MAX_IMAGE_PIXELS:
                    raise ValueError("Image dimensions exceed the allowed limit")
                if getattr(image, "n_frames", 1) != 1:
                    raise ValueError("Animated images are not supported")
                image.load()
                oriented = ImageOps.exif_transpose(image)
                try:
                    # Copy pixels into a metadata-free image before canonical save.
                    has_alpha = "A" in oriented.getbands() or "transparency" in oriented.info
                    mode = "L" if expected_format == "JPEG" and oriented.mode == "L" else (
                        "RGB" if expected_format == "JPEG" or not has_alpha else "RGBA"
                    )
                    clean_image = Image.new(mode, oriented.size)
                    converted = oriented.convert(mode)
                    clean_image.paste(converted)
                    converted.close()
                    return clean_image
                finally:
                    if oriented is not image:
                        oriented.close()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is not a valid supported image",
        ) from exc


async def save_listing_image(file: UploadFile) -> str:
    mime_type = (file.content_type or "").lower().split(";", 1)[0].strip()
    image_spec = _MIME_FORMATS.get(mime_type)
    settings = get_settings()
    if image_spec is None or mime_type not in settings.ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image type. Allowed: JPEG, PNG, WEBP",
        )

    content = await _read_bounded(file, settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024)
    image = _decode_image(content, image_spec[0])
    filename = f"{uuid.uuid4().hex}{image_spec[1]}"
    temporary_path: str | None = None
    try:
        upload_dir = ensure_upload_dir()
        destination = upload_dir / filename
        with tempfile.NamedTemporaryFile(dir=upload_dir, suffix=".tmp", delete=False) as temp_file:
            temporary_path = temp_file.name
        image.save(temporary_path, format=image_spec[0])
        os.replace(temporary_path, destination)
    finally:
        image.close()
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)
    return f"/uploads/listings/{filename}"
