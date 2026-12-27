"""Shared test data builders."""


async def collect_paginated(client, url: str, *, params=None, headers=None) -> list[dict]:
    """Read every page of a global feed without assuming it was initially empty."""
    items = []
    page = 1
    while True:
        response = await client.get(url, params={**(params or {}), "page": page, "page_size": 100}, headers=headers)
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["page"] == page and result["page_size"] == 100
        if page == 1:
            total, pages = result["total"], result["pages"]
        else:
            assert (result["total"], result["pages"]) == (total, pages)
        items.extend(result["items"])
        if page >= pages:
            break
        page += 1
    assert len(items) == total
    assert len({item["id"] for item in items}) == total
    return items


def square(lng: float = 77.0, lat: float = 23.0, size: float = 0.001) -> dict:
    """A closed axis-aligned GeoJSON polygon with its south-west corner at (lng, lat)."""

    return {
        "type": "Polygon",
        "coordinates": [[[lng, lat], [lng + size, lat], [lng + size, lat + size], [lng, lat + size], [lng, lat]]],
    }
