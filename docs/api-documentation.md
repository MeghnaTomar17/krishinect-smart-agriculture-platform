# KrishiNect API Documentation (Scaffold)

Base URL (local): `http://localhost:8000`  
API prefix: `/api/v1`  
OpenAPI (when running): `/api/docs`

> **Status**: Endpoints are defined as router placeholders. Implement in Phase 1 without changing URL structure where possible.

## Authentication

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | `/api/v1/auth/register/farmer` | Farmer registration | Public |
| POST | `/api/v1/auth/register/buyer` | Buyer registration | Public |
| POST | `/api/v1/auth/login` | Login, returns JWT | Public |

**Future**: refresh tokens, password reset.

## Users

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/api/v1/users/me` | Current user | JWT |

## Farmers

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/api/v1/farmers/me` | Farmer profile | Farmer |
| PUT | `/api/v1/farmers/me` | Update profile | Farmer |
| GET | `/api/v1/farmers/stats` | Dashboard stats | Farmer |

## Buyers

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/api/v1/buyers/me` | Buyer profile | Buyer |
| PUT | `/api/v1/buyers/me` | Update profile | Buyer |

## Marketplace (Crops)

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/api/v1/crops` | List/search listings | Optional |
| POST | `/api/v1/crops` | Create listing | Farmer |
| GET | `/api/v1/crops/{id}` | Listing detail | Optional |
| PUT | `/api/v1/crops/{id}` | Update listing | Farmer (owner) |
| DELETE | `/api/v1/crops/{id}` | Delete listing | Farmer (owner) |
| GET | `/api/v1/crops/categories` | Crop categories | Public |

Query params (planned): `q`, `category`, `min_price`, `max_price`, `page`, `page_size`.

## Mandi Prices

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/api/v1/mandi/prices` | Filtered price list | Public/JWT |
| GET | `/api/v1/mandi/prices/history` | Historical series | Public/JWT |

Query params (planned): `state`, `crop`, `from_date`, `to_date`.

## GIS / Maps

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/api/v1/maps/farms` | Farmer farm locations (GeoJSON) | Farmer |
| POST | `/api/v1/maps/farms` | Create farm location | Farmer |
| PUT | `/api/v1/maps/farms/{id}` | Update geometry | Farmer |
| DELETE | `/api/v1/maps/farms/{id}` | Remove location | Farmer |

## Messages

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/api/v1/messages` | Inbox / threads | JWT |
| POST | `/api/v1/messages` | Send message | JWT |
| PATCH | `/api/v1/messages/{id}/read` | Mark read | JWT |

## Notifications

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/api/v1/notifications` | List notifications | JWT |
| PATCH | `/api/v1/notifications/{id}/read` | Mark read | JWT |

## Health

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Liveness probe |

## Error Format (planned)

```json
{
  "detail": "Human-readable message",
  "code": "ERROR_CODE"
}
```

## Versioning

- v1 under `/api/v1`
- Breaking changes require `/api/v2` or negotiated deprecation headers
