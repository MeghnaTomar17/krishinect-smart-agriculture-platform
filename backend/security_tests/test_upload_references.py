"""Database-independent checks for listing image references."""

from app.core.config import get_settings
from app.utils.uploads import has_stored_listing_image


def test_listing_image_reference_must_be_an_existing_direct_upload_file(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "UPLOAD_DIR", str(tmp_path))
    listing_directory = tmp_path / "listings"
    listing_directory.mkdir()
    (listing_directory / "stored-image.png").write_bytes(b"verified by the upload pipeline elsewhere")

    assert has_stored_listing_image("/uploads/listings/stored-image.png") is True
    assert has_stored_listing_image("/uploads/listings/missing.png") is False
    assert has_stored_listing_image("/uploads/listings/../private.png") is False
    assert has_stored_listing_image("/uploads/listings/nested/file.png") is False
    assert has_stored_listing_image("/uploads/listings\\private.png") is False
