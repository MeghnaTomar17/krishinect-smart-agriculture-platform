# KrishiNect Database Schema

Database: **PostgreSQL 16+** with **PostGIS** extension.  
ORM: SQLAlchemy 2.x. Migrations: Alembic.

> Tables below are **design documentation**. SQLAlchemy models in `backend/app/models/` are placeholders until Phase 1 migration `001_initial`.

## Entity Relationship Overview

```mermaid
erDiagram
    users ||--o| farmers : extends
    users ||--o| buyers : extends
    farmers ||--o{ crop_listings : sells
    crop_categories ||--o{ crop_listings : categorizes
    farmers ||--o{ farm_locations : owns
    crop_categories ||--o{ mandi_prices : priced
    users ||--o{ messages : sends
    users ||--o{ notifications : receives
    crop_listings ||--o{ messages : context
```

---

## users

**Purpose**: Authentication identity for all roles.

| Column (planned) | Type | Notes |
|------------------|------|-------|
| id | UUID PK | |
| email | VARCHAR UNIQUE | Login |
| hashed_password | VARCHAR | bcrypt |
| role | ENUM | farmer, buyer, admin (future) |
| is_active | BOOLEAN | Soft disable |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

**Relationships**: 1:1 `farmers` or `buyers` (mutually exclusive per account type).

**Scalability**: Index on `email`; partition not required early. Consider read-through cache for session lookups later.

---

## farmers

**Purpose**: Farmer-specific profile linked to `users`.

| Column (planned) | Type | Notes |
|------------------|------|-------|
| id | UUID PK | |
| user_id | UUID FK UNIQUE | → users |
| display_name | VARCHAR | |
| phone | VARCHAR | Optional |
| district | VARCHAR | |
| state | VARCHAR | |
| created_at | TIMESTAMPTZ | |

**Relationships**: 1:N `crop_listings`, 1:N `farm_locations`.

**Scalability**: Index `state` for regional analytics; denormalized stats table optional at scale.

---

## buyers

**Purpose**: Buyer profile for marketplace and messaging.

| Column (planned) | Type | Notes |
|------------------|------|-------|
| id | UUID PK | |
| user_id | UUID FK UNIQUE | → users |
| display_name | VARCHAR | |
| organization | VARCHAR | Optional |
| phone | VARCHAR | |
| created_at | TIMESTAMPTZ | |

**Relationships**: Participates in `messages` as sender/recipient via `users.id`.

---

## crop_categories

**Purpose**: Taxonomy for listings and mandi prices.

| Column (planned) | Type | Notes |
|------------------|------|-------|
| id | UUID PK | |
| name | VARCHAR | |
| slug | VARCHAR UNIQUE | URL-safe |
| parent_id | UUID FK NULL | Self-reference |

**Scalability**: Small reference table; cache in application memory or Redis.

---

## crop_listings

**Purpose**: Marketplace produce listings.

| Column (planned) | Type | Notes |
|------------------|------|-------|
| id | UUID PK | |
| farmer_id | UUID FK | → farmers |
| category_id | UUID FK | → crop_categories |
| title | VARCHAR | |
| description | TEXT | |
| price_per_unit | NUMERIC | |
| quantity | NUMERIC | |
| unit | VARCHAR | quintal, kg, etc. |
| status | ENUM | draft, active, sold, archived |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

**Indexes (planned)**: `(status, category_id, created_at DESC)` for browse/search.

**Scalability**: Full-text search (PostgreSQL `tsvector`) or Elasticsearch for large catalogs.

---

## farm_locations

**Purpose**: Geospatial farm parcels (PostGIS).

| Column (planned) | Type | Notes |
|------------------|------|-------|
| id | UUID PK | |
| farmer_id | UUID FK | → farmers |
| name | VARCHAR | |
| geometry | GEOMETRY(Geometry, 4326) | Point or polygon |
| area_hectares | FLOAT | Optional |
| created_at | TIMESTAMPTZ | |

**Indexes**: GiST on `geometry`.

**Scalability**: Tile caching for map layers; simplify geometries for low zoom levels.

---

## mandi_prices

**Purpose**: Government/market price records by state and date.

| Column (planned) | Type | Notes |
|------------------|------|-------|
| id | UUID PK | |
| crop_id | UUID FK | → crop_categories |
| state | VARCHAR | |
| mandi_name | VARCHAR | Optional |
| price_min | NUMERIC | |
| price_max | NUMERIC | |
| price_modal | NUMERIC | |
| price_date | DATE | |

**Indexes**: `(state, crop_id, price_date DESC)`.

**Scalability**: **Partition by `price_date`** (monthly/yearly) when volume grows; archive cold partitions to object storage. Feeds Phase 2 price forecasting.

---

## messages

**Purpose**: Internal buyer ↔ farmer communication.

| Column (planned) | Type | Notes |
|------------------|------|-------|
| id | UUID PK | |
| sender_id | UUID FK | → users |
| recipient_id | UUID FK | → users |
| listing_id | UUID FK NULL | → crop_listings |
| body | TEXT | |
| status | ENUM | sent, read, archived |
| created_at | TIMESTAMPTZ | |

**Future**: `conversation_id` for threading; WebSocket delivery.

**Scalability**: Partition or archive messages older than N months.

---

## notifications

**Purpose**: In-app alerts (messages, listings, mandi).

| Column (planned) | Type | Notes |
|------------------|------|-------|
| id | UUID PK | |
| user_id | UUID FK | → users |
| type | VARCHAR | message, listing, mandi_alert |
| payload | JSONB | Flexible metadata |
| is_read | BOOLEAN | |
| created_at | TIMESTAMPTZ | |

**Scalability**: TTL cleanup job; push channel table separate if email/SMS added.

---

## Migration Strategy

1. Enable PostGIS: `CREATE EXTENSION IF NOT EXISTS postgis;`
2. Initial Alembic revision for all tables above
3. Seed `crop_categories` via `init_db.py` (idempotent)

## Related

- [gis-module.md](./gis-module.md)
- [architecture.md](./architecture.md)
