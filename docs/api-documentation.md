# KrishiNect API reference

This page describes the routes currently registered in backend/app/main.py. It is an implementation snapshot, not a claim that every roadmap API or workflow is complete.

Base URL for local development: http://localhost:8000
Versioned prefix: /api/v1
OpenAPI: /api/docs

## Weather and farmer analytics

- `GET /api/v1/weather/current?latitude={lat}&longitude={lon}&days=1` and `GET /api/v1/weather/forecast?latitude={lat}&longitude={lon}&days=7` return provider-sourced current conditions and daily forecast. Coordinates and day count are range checked. These coordinate endpoints are unavailable while `WEATHER_PROVIDER=disabled`.
- `GET /api/v1/weather/farms/{farm_id}?days=7` requires a farmer token and resolves only a farm owned by that farmer. Farm geometry is reduced to its PostGIS centroid.
- Weather includes provider attribution, observation/fetch timestamps, timezone, and `is_stale`. The process-local cache is bounded by freshness and stale TTL settings. On provider failure, a cached result may be returned as stale; otherwise the response is 503. No fallback observations are fabricated.
- `WEATHER_PROVIDER` defaults to `disabled`; `open_meteo` enables the current Open-Meteo adapter. Review the provider terms and commercial license requirement in `MANUAL_ACTIONS.md` before enabling. Provider units must match Celsius/kmh/mm.
- `GET /api/v1/analytics/farmer?from_date=YYYY-MM-DD&to_date=YYYY-MM-DD` requires a farmer token. The inclusive range is limited to 365 days. It returns listing creation counts, current listing statuses, active quantity and average active listing price grouped by recorded unit, farm count and recorded area. It does not represent completed sales or revenue.
- Buyer analytics currently show only real market prices from the existing Mandi dashboard API. Admin analytics has an internal planning contract only; no admin analytics route is registered.

## Authentication and profiles

| Method | Path | Access |
|---|---|---|
| POST | /api/v1/auth/register/farmer | Public |
| POST | /api/v1/auth/register/buyer | Public |
| POST | /api/v1/auth/login | Public |
| GET | /api/v1/users/me | Authenticated |
| GET, PUT | /api/v1/farmers/me | Farmer |
| GET | /api/v1/farmers/stats | Farmer |
| GET, PUT | /api/v1/buyers/me | Buyer |

The current token response contains a short-lived bearer access token. The refresh credential is an HttpOnly cookie; session state and revocation are stored server-side. Registration requires email verification before login.

## Marketplace

| Method | Path | Access |
|---|---|---|
| GET | /api/v1/crops/categories | Public |
| GET | /api/v1/crops/listings | Public |
| GET | /api/v1/crops/listings/mine | Farmer |
| GET | /api/v1/crops/listings/analytics | Farmer |
| GET | /api/v1/crops/listings/{listing_id} | Active listings public; non-active detail is owner-only (optional bearer token) |
| POST | /api/v1/crops/listings | Farmer |
| PUT | /api/v1/crops/listings/{listing_id} | Listing owner |
| PATCH | /api/v1/crops/listings/{listing_id}/status | Listing owner |
| DELETE | /api/v1/crops/listings/{listing_id} | Listing owner; currently returns 409 until roadmap-required soft deletion and retention are implemented |
| POST | /api/v1/crops/uploads/image | Farmer |

Browse returns active listings and supports page, page_size, search (title/description), category_id, state, district, min_price, max_price, min_quantity, max_quantity, sort_by and sort_order. Tied sort keys use listing ID as a stable secondary order. Draft/sold/archived records are available only from the owner-scoped management API and owner detail route. Orders, purchase requests, payments, negotiation, favourites, and reviews are not implemented. Listing writes accept only server-upload paths that resolve to an existing direct child file of the configured listings upload directory; invalid/missing files are rejected before database writes.

Current state policy is limited to the available enum: draft → active (publish); active → sold or archived; archived → active; sold is terminal and cannot be edited. Creation may start as draft or active. Hard deletion is intentionally blocked with HTTP 409 because the authoritative roadmap requires soft deletion and the schema has no retained/deleted state. Archiving is the available unpublish action. No migration was added.

The farmer-only image upload endpoint accepts JPEG, PNG, and WEBP. It enforces the configured byte limit, verifies decoded file format and dimensions, and re-encodes images before storing them under the configured local upload directory with atomic publication. Storage is currently publicly mounted static content. Replaced or unassociated files are retained pending owner-approved cleanup/retention behavior; production object storage is not implemented.

## Mandi prices

| Method | Path | Access |
|---|---|---|
| GET | /api/v1/mandi/prices | Public |
| GET | /api/v1/mandi/filters | Public |
| GET | /api/v1/mandi/history | Public |
| GET | /api/v1/mandi/dashboard | Public |

These are database-backed query surfaces. A live, traceable market-data source is not configured; explicitly seeded demonstration data must not be presented as current market prices.

## Farm GIS

| Method | Path | Access |
|---|---|---|
| GET | /api/v1/maps/farms | Farmer; existing unpaged compatibility route |
| GET | /api/v1/maps/farms/page?page=1&page_size=20 | Farmer; bounded page, maximum 100 |
| GET | /api/v1/maps/farms/{farm_id} | Farm owner |
| POST | /api/v1/maps/farms | Farmer |
| PUT, DELETE | /api/v1/maps/farms/{farm_id} | Farm owner |
| POST | /api/v1/maps/farms/import | Farmer; atomic GeoJSON import, 1–100 features |
| GET | /api/v1/maps/farms/intersecting | Farmer; bounded WGS84 bounding box |
| GET | /api/v1/maps/farms/nearby | Farmer; up to 50 km, 100 results max |

Input geometry is 2D Point, Polygon or MultiPolygon GeoJSON in `[longitude, latitude]`, EPSG:4326. Invalid types/coordinates, empty/self-intersecting polygons, unclosed rings, and inputs exceeding 10,000 positions are rejected without echoing submitted geometry. Polygon area is computed by PostGIS geography and returned in hectares; optional Point area is manually supplied. Existing GiST geometry index is `idx_farm_locations_geometry`; no migration was added. PostGIS-backed endpoint behavior and query plans have not been verified against a disposable database.

Malformed geometry requests use HTTP 422 with the safe response code `INVALID_GEOMETRY`; submitted coordinate values are not echoed.

## Messaging and notifications
| POST | /api/v1/messages | Authenticated |
| GET | /api/v1/messages/threads | Authenticated |
| GET | /api/v1/messages/with/{other_user_id} | Authenticated |
| PATCH | /api/v1/messages/{message_id}/read | Message recipient |
| GET | /api/v1/notifications?unread_only=false&limit=20&offset=0 | Authenticated recipient |
| GET | /api/v1/notifications/unread-count | Authenticated recipient |
| PATCH | /api/v1/notifications/{notification_id}/read | Notification owner |
| PATCH | /api/v1/notifications/read-all | Authenticated recipient |

Conversation history at `GET /api/v1/messages/with/{other_user_id}` accepts `limit` (default 50, maximum 100), `before_created_at`, and `before_id`. The first request returns the newest available page, in ascending `(created_at, id)` order within that page for chronological chat display. The UUID is the deterministic tie-breaker when timestamps are equal; it does not represent insertion order. It retains the existing JSON array response; pagination metadata is returned in `X-Has-More`, `X-Next-Before-Created-At`, and `X-Next-Before-Id` headers. Those headers are exposed through CORS for the frontend. When more history exists, the cursor identifies the oldest returned message, not the lookahead row. Supply both header values together, unchanged, to fetch the preceding page strictly older than that `(created_at, id)` tuple; prepend the older page to the current conversation. At the last page, `X-Has-More` is `false` and the next-cursor headers are absent. Each request remains scoped to messages exchanged between the authenticated user and the specified participant. Opening a conversation marks incoming messages and their related message notifications read in the same transaction. Thread summaries are assembled in one grouped query rather than per-thread lookups. The frontend refreshes the selected conversation over HTTP every 15 seconds while visible; delivery is polling-based, not WebSocket real-time.

Sending a message writes one `message.received` in-app notification for the recipient in the same database transaction. Notification list responses are restricted to the authenticated user's records; `unread_only` filters unread records, `limit` is bounded from 1 to 100, `offset` is nonnegative, and the response uses the existing array contract with `X-Has-More`. `unread-count` reports the complete recipient-scoped unread total; `read-all` marks only that recipient's unread rows. For message notifications, the API checks references in one batched query and returns `payload.message_available`; a valid reference includes the authoritative `sender_id`, while deleted, malformed, or recipient-mismatched references set it to `false` and clear the sender link. The UI opens the recipient-authorized conversation and focuses the referenced message if it is in the loaded history. Mark-read is idempotent and returns 404 for IDs outside the owner's scope. Errors use the common `{detail, code}` response shape. Push/email delivery, preferences, and retention are not configured.

## Recommendations

| Method | Path | Access |
|---|---|---|
| POST | /api/v1/crop-recommendation | Farmer |
| POST | /api/v1/fertilizer-recommendation | Farmer |

These backend routes call the existing standalone inference services. Their model artifacts and training are owner-maintained; live deployment integration has not been verified by this audit.

## Health and error responses

| Method | Path | Description |
|---|---|---|
| GET | /health | API process liveness |

Responses retain a string detail field and include a stable code. Validation errors use VALIDATION_ERROR and do not include rejected input. Unexpected errors return a generic INTERNAL_ERROR response.

Notifications, weather, and analytics have partial registered APIs documented above or in their feature sections. They are not complete product workflows. Order and admin APIs remain absent.
# Authentication lifecycle (Phase 03)

All lifecycle routes use the `/api/v1/auth` prefix. Registration is now an email-verification flow and returns HTTP 202 with a generic message; it does not return a session until the account verifies its address. Existing accounts were grandfathered as verified by migration `004_auth_lifecycle`.

| Method and route | Purpose | Response / protection |
|---|---|---|
| `POST /register/farmer`, `POST /register/buyer` | Create account and send verification link | Generic `202`; throttled; no token returned |
| `POST /email/verification/request` | Request a verification email | Generic `202`, does not require login |
| `POST /email/verification/confirm` | Consume a single-use verification token | `204`; token supplied in JSON |
| `POST /login` | Start a persistent session | Short-lived access token JSON; refresh and CSRF cookies |
| `POST /refresh` | Rotate refresh token and CSRF value | Access token JSON; requires cookies and `X-CSRF-Token` |
| `POST /logout` | Revoke cookie's session | `204`; requires CSRF cookie/header |
| `POST /logout-all` | Revoke every account session | `204`; requires authenticated bearer token |
| `GET /sessions` | List active sessions for the authenticated user | `200`; marks current session |
| `DELETE /sessions/{session_id}` | Revoke one owned session | `204`; non-owned IDs are a no-op |
| `POST /password/change` | Change current user's password and rotate current session | Authenticated; JSON `current_password`, `new_password` |
| `POST /password/forgot` | Request password reset | Generic `202`; no session required |
| `POST /password/reset` | Consume single-use reset token | `204`; JSON `token`, `new_password` |

New passwords require at least 12 characters and at most 72 UTF-8 bytes to avoid bcrypt truncation ambiguity. Access and refresh tokens are never returned together: refresh credentials are HttpOnly cookies. Email action tokens are stored as hashes and carried in URL fragments in outbound links. See [AUTHENTICATION_ARCHITECTURE.md](engineering/AUTHENTICATION_ARCHITECTURE.md) for cookie, CSRF, session, rate-limit and provider details.
