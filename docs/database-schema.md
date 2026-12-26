# KrishiNect Database Schema

Database: **PostgreSQL 16+** with **PostGIS** extension.  
ORM: SQLAlchemy 2.x. Migrations: Alembic.

> This document describes the current intended domain schema. SQLAlchemy models are implemented under `backend/app/models/`; Alembic revisions `001_initial`, `002_marketplace_mandi`, and `003_domain_integrity_constraints` exist. Revision 003 adds core price/quantity checks. It has not been applied or validated against a live disposable database in this work.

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

**Database checks**: listing unit price and quantity must be positive (revision 003).

**Scalability**: Full-text search (PostgreSQL `tsvector`) or Elasticsearch for large catalogs.

---

## farm_locations (current)

**Purpose**: Geospatial farm parcels (PostGIS).

| Column (planned) | Type | Notes |
|------------------|------|-------|
| id | UUID PK | |
| farmer_id | UUID FK | → farmers |
| name | VARCHAR | |
| geometry | GEOMETRY(Geometry, 4326) | API domain accepts 2D Point, Polygon, MultiPolygon in WGS84 / EPSG:4326 |
| area_hectares | FLOAT | Polygon area is PostGIS geography surface area in hectares; Point area is optional/manual |
| created_at | TIMESTAMPTZ | |

**Indexes**: `ix_farm_locations_farmer_id`; GiST `idx_farm_locations_geometry`.

**Relationship**: multiple farm locations per farmer. Farm crop history, season, soil, activity, and archive/deletion audit entities do not exist. See [GIS gap analysis](engineering/GIS_GAP_ANALYSIS.md) for the design proposal and owner decisions.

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

**Database check**: `0 <= price_min <= price_modal <= price_max` (revision 003).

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
