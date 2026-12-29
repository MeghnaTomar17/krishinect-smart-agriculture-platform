"""Safe, stable API error responses."""

from logging import getLogger

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = getLogger(__name__)

_SAFE_HTTP_DETAILS = frozenset(
    {
        "A crop cycle needs its field",
        "Administrator accounts cannot be changed here",
        "Administrators cannot change their own account",
        "Account is inactive",
        "Boundary area is calculated from the polygon",
        "Bounding box bounds are invalid",
        "Buyer profile required",
        "Database is unavailable",
        "Cannot inquire about your own listing",
        "Cannot message yourself",
        "Could not validate credentials",
        "Crop cycle is closed",
        "Crop cycle not found",
        "CSRF validation failed",
        "Current password is incorrect",
        "Email already registered",
        "Email delivery is not configured",
        "Farm has active fields",
        "Farm is archived",
        "Farm not found",
        "Forecast horizon exceeds configured limit",
        "Field boundary is too small",
        "Field is archived",
        "Field not found",
        "Field was changed elsewhere. Reload and try again",
        "Every imported farm needs a name property",
        "Farmer profile not found",
        "Farmer profile required",
        "Harvest date cannot be before sowing date",
        "Harvest date is required",
        "Harvest details require a harvested crop cycle",
        "Harvest quantity and unit go together",
        "Distance search needs a location",
        "Choose a unit for price or quantity comparisons",
        "Idempotency key was already used for a different request",
        "Image exceeds the configured upload size limit",
        "Inquiry cannot change from its current status",
        "Inquiry not found",
        "Incorrect email or password",
        "Invalid category",
        "Invalid conversation cursor",
        "Invalid conversation partner",
        "Invalid crop cycle status change",
        "Invalid timeline cursor",
        "Latitude and longitude go together",
        "Record is already voided",
        "Record not found",
        "Listing not found",
        "Message not found",
        "Not your message",
        "Notification not found",
        "Recipient not found",
        "Requires admin role",
        "Requires buyer role",
        "Requires farmer role",
        "Report is already closed",
        "Report not found",
        "Request failed",
        "Request validation failed",
        "Requested quantity exceeds the listed quantity",
        "This link is invalid or expired",
        "Too many requests. Try again later",
        "Point area must be a finite nonnegative number",
        "Prediction not found",
        "Expected a multipart leaf image",
        "Invalid disease upload or location",
        "Disease detection service is unavailable",
        "Disease detection service returned an invalid response",
        "Intelligence service is unavailable",
        "Intelligence service returned an invalid response",
        "Unsupported qualified input combination",
        "Observation must be inside the selected field boundary",
        "Select a polygon field or leave the observation unassigned",
        "Unsupported image type. Allowed: JPEG, PNG, WEBP",
        "Uploaded file is not a valid supported image",
        "User not found",
        "Weather data is currently unavailable",
        "recipient_id or listing_id is required",
    }
)


def request_validation_error_handler(
    _: Request,
    error: RequestValidationError,
) -> JSONResponse:
    """Return a generic validation response without serializing rejected input."""

    # Inspect only field paths. Never serialize validation values, which may contain
    # passwords, tokens, or arbitrary GeoJSON supplied by the caller.
    is_geometry_error = any(
        "geojson" in item.get("loc", ()) or "geometry" in item.get("loc", ()) for item in error.errors()
    )
    if is_geometry_error:
        return JSONResponse(
            status_code=422,
            content={
                "detail": "Farm geometry is invalid. Check its type, WGS84 coordinates, closed rings, and topology.",
                "code": "INVALID_GEOMETRY",
            },
        )
    return JSONResponse(
        status_code=422,
        content={"detail": "Request validation failed", "code": "VALIDATION_ERROR"},
    )


def http_error_handler(
    _: Request,
    error: StarletteHTTPException,
) -> JSONResponse:
    """Keep existing detail strings while adding a stable machine-readable code."""

    detail = error.detail if isinstance(error.detail, str) and error.detail in _SAFE_HTTP_DETAILS else "Request failed"
    return JSONResponse(
        status_code=error.status_code,
        content={"detail": detail, "code": f"HTTP_{error.status_code}"},
        headers=error.headers,
    )


def unexpected_error_handler(_: Request, error: Exception) -> JSONResponse:
    """Hide exception messages and log only non-sensitive exception metadata."""

    logger.error("Unhandled API exception (type=%s)", type(error).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "code": "INTERNAL_ERROR"},
    )
