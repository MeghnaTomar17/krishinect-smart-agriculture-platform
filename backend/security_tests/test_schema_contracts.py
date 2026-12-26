"""Database-free checks that ORM declarations match integrity expectations."""

from app.models.crop_listing import CropListing
from app.schemas.crop import CropListingCreate, CropListingUpdate
from app.models.mandi_price import MandiPrice
from app.models.message import Message
from app.models.notification import Notification
from app.models.user import User


def test_orm_enums_use_the_native_types_created_by_initial_migration() -> None:
    expected = {
        User.__table__.c.role.type.name: "user_role",
        CropListing.__table__.c.status.type.name: "listing_status",
        Message.__table__.c.status.type.name: "message_status",
    }

    assert set(expected) == {"user_role", "listing_status", "message_status"}
    assert all(
        column.type.native_enum
        for column in (
            User.__table__.c.role,
            CropListing.__table__.c.status,
            Message.__table__.c.status,
        )
    )


def test_orm_has_core_listing_and_mandi_integrity_constraints() -> None:
    listing_checks = {constraint.name for constraint in CropListing.__table__.constraints}
    mandi_checks = {constraint.name for constraint in MandiPrice.__table__.constraints}

    assert "ck_crop_listings_price_positive" in listing_checks
    assert "ck_crop_listings_quantity_positive" in listing_checks
    assert "ck_mandi_prices_valid_price_range" in mandi_checks


def test_orm_metadata_retains_migrated_listing_indexes_and_defaults() -> None:
    listing_indexes = {index.name for index in CropListing.__table__.indexes}

    assert "ix_crop_listings_status" in listing_indexes
    assert "ix_crop_listings_title_search" in listing_indexes


def test_listing_input_normalizes_text_and_rejects_untrusted_image_urls() -> None:
    import uuid

    valid_payload = {
        "category_id": uuid.uuid4(),
        "title": "  Wheat lot  ",
        "price_per_unit": "12.50",
        "quantity": "4",
        "unit": " kg ",
        "image_url": "/uploads/listings/image.jpg",
    }
    parsed = CropListingCreate.model_validate(valid_payload)
    assert parsed.title == "Wheat lot"
    assert parsed.unit == "kg"

    try:
        CropListingCreate.model_validate({**valid_payload, "title": "  a  "})
    except ValueError:
        pass
    else:
        raise AssertionError("Title shorter than three characters after trimming was accepted")

    for image_url in (
        "https://untrusted.example/image.jpg",
        "/uploads/listings/../secret.jpg",
        "/uploads/listings/image.jpg?remote=1",
    ):
        try:
            CropListingCreate.model_validate({**valid_payload, "image_url": image_url})
        except ValueError:
            pass
        else:
            raise AssertionError("Untrusted listing image URL was accepted")


def test_listing_update_rejects_null_for_non_nullable_columns() -> None:
    try:
        CropListingUpdate.model_validate({"title": None})
    except ValueError:
        pass
    else:
        raise AssertionError("Explicit null for a required listing field was accepted")
    assert CropListing.__table__.c.status.server_default is not None
    assert User.__table__.c.is_active.server_default is not None
    assert Message.__table__.c.status.server_default is not None
    assert Notification.__table__.c.payload.server_default is not None
    assert Notification.__table__.c.is_read.server_default is not None
