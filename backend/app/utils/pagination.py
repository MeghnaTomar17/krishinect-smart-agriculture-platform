"""Offset/limit pagination helpers."""

import math


def build_paginated_response(
    items: list,
    total: int,
    page: int,
    page_size: int,
) -> dict:
    pages = math.ceil(total / page_size) if page_size else 0
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages,
    }
