"""
KrishiNect - core/constants.py

Purpose:
    Application-wide constants (roles, statuses, limits) to avoid magic strings.

Responsibilities:
    - User roles, listing statuses, message types
    - Pagination defaults and validation bounds

Future Dependencies:
    - models, schemas, services, validators

TODOs:
    - Align with database CHECK constraints and enum types in Alembic migrations
"""

from enum import Enum


class UserRole(str, Enum):
    FARMER = "farmer"
    BUYER = "buyer"
    ADMIN = "admin"  # Guard foundation exists; admin routes/workflows remain unimplemented.


class ListingStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    SOLD = "sold"
    ARCHIVED = "archived"


class MessageStatus(str, Enum):
    SENT = "sent"
    READ = "read"
    ARCHIVED = "archived"


DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100
