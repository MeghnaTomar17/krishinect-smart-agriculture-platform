"""Image upload helpers."""

import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings


def ensure_upload_dir() -> Path:
    settings = get_settings()
    upload_dir = Path(settings.UPLOAD_DIR) / "listings"
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir


async def save_listing_image(file: UploadFile) -> str:
    settings = get_settings()
    if file.content_type not in settings.ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image type. Allowed: JPEG, PNG, WEBP",
        )

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Image exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit",
        )

    extension = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
    }[file.content_type]
    filename = f"{uuid.uuid4().hex}{extension}"
    upload_dir = ensure_upload_dir()
    destination = upload_dir / filename
    destination.write_bytes(content)
    return f"/uploads/listings/{filename}"
