"""
KrishiNect - schemas/mandi.py

Purpose:
    Mandi price query and response DTOs.

Future Dependencies:
    - mandi router, mandi_service, useMandi hook

TODOs:
    - MandiPriceFilter (state, crop, date range), paginated response
"""

class MandiPriceFilterPlaceholder:
    state: str | None = None
    crop_slug: str | None = None
    from_date: str | None = None
    to_date: str | None = None
