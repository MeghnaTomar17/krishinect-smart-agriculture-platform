# Authentication lifecycle and security decisions

## Status

The Phase 03 implementation adds persistent sessions, rotating refresh credentials, email verification and password recovery, database-backed throttling, and browser flows. Backend integration coverage has been added; check the implementation log and testing strategy for the latest exact run totals. SMTP delivery and production deployment remain unverified until the owner configures a provider and HTTPS origin.

## Token transport and storage

- Access tokens are signed HS256 JWTs with `sub`, `role`, `sid`, `jti`, `iss`, `aud`, `iat`, `nbf`, and `exp`. Default access lifetime is 15 minutes and the setting is bounded to 1–60 minutes. Decode pins HS256 and requires issuer, audience, and time/identity claims.
- The access token is returned in JSON and kept in frontend memory only. The legacy `krishinect_token` localStorage entry is removed at API module initialization; no long-lived credential is written to web storage.
- Opaque refresh tokens are generated with a cryptographic RNG, SHA-256 hashed in PostgreSQL, and transported in an HttpOnly, SameSite=Lax cookie. Default session lifetime is 30 days (configurable, maximum 90 days). Secure cookies use the `__Host-` prefix, `Secure`, and `/` path when `AUTH_COOKIE_SECURE=true`.
- A separate random CSRF value is stored hashed in the session and sent in a same-site, JavaScript-readable cookie plus `X-CSRF-Token` header for refresh/logout. Refresh rotates both the refresh token and CSRF value. Browser deployments must serve API and UI on the same origin and use HTTPS (`VITE_API_URL` empty/same-origin proxy); a split API/UI origin cannot read the host-only CSRF cookie with this design.
- Production settings reject disabled secure cookies, non-HTTPS/mismatched `FRONTEND_BASE_URL`, local CORS origins, and the test-only memory mail provider.

## Session lifecycle

Registration creates an unverified account and sends a single-use 24-hour verification link. Existing accounts receive `email_verified_at = created_at` during migration so they remain usable without re-registration. Login remains unavailable until verification for new accounts.

Login creates an `auth_sessions` row and hashed `auth_refresh_tokens` row. Each access request checks session ownership, expiry, revocation, user active state, and JWT role against the database. Refresh locks the token and session rows, verifies CSRF and expiry, marks the old token used, creates its replacement, and updates CSRF in one transaction. Reuse of a consumed refresh token revokes every session for that user. Concurrent refreshes serialize on row locks; the loser is treated as replay and the account's sessions are revoked. This is intentionally strict and can require reauthentication after a cross-tab refresh race.

Individual session revocation, current-session logout, and logout-all revoke session rows and refresh credentials. Password change and reset revoke all prior sessions; password change issues a fresh current session. Inactive-account use revokes its sessions at the next authenticated request or refresh.

## Account recovery and email

Email verification and password-reset tokens are cryptographically random and stored only as SHA-256 hashes. They have separate purpose, expiry, and single-use checks. Reset links expire after 30 minutes; verification links after 24 hours. Password reset responses and verification-request responses are generic. Registration is also generic for duplicate addresses. Tokens are not returned from production endpoints or logged; email links place tokens in URL fragments so the browser's initial HTTP request and Referer do not include them.

`EmailSender` is provider-independent. `EMAIL_PROVIDER=memory` is allowed only in `APP_ENV=test` and is used by integration tests. The built-in SMTP adapter uses STARTTLS and requires host, username, password, and sender address. `disabled` is the default; registration and account-link requests return a generic 503 until a delivery adapter is configured. SMTP delivery has not been verified.

## Abuse controls and trade-offs

Rate limits are fixed-window counters in `auth_rate_limit_buckets`, updated atomically by PostgreSQL upsert so multiple API workers share state. Keys are SHA-256 hashes of scope and identity; IP addresses or emails are not stored in plaintext by this table. Current limits: registration 60/IP/hour and 5/email/hour; login 100/IP and 10/email per 15 minutes; password-reset and email-verification requests 30/IP and 5/email per hour; refresh 100/IP and 30/token per 15 minutes; action-token consumption 10/token+IP/hour. Expired buckets are pruned opportunistically after one day. Trust-proxy forwarding headers are not enabled: behind a reverse proxy, deploy with a trusted ASGI proxy configuration that sets `request.client` correctly; do not trust arbitrary forwarded headers.

CORS continues to allow explicit configured origins with credentials and no wildcard. Security headers include MIME sniffing/frame protections, referrer and permissions policies, and a restrictive API Content-Security-Policy. The API docs routes are exempted from the strict CSP so their UI assets continue working.

## Persistence and migration

Alembic revision `004_auth_lifecycle` adds nullable `users.email_verified_at` and the `auth_sessions`, `auth_refresh_tokens`, `auth_action_tokens`, and `auth_rate_limit_buckets` tables. Existing rows are grandfathered as verified. Foreign keys cascade with account/session deletion, token hashes are unique, expiry/enum-like purpose and revocation reason checks are enforced, and lookup/expiry indexes support lifecycle queries. Downgrade removes only this phase's columns/tables/indexes/constraints; it discards newly captured verification and session history, so downgrade is for controlled schema rollback, not routine production operation.

## API and frontend routes

API routes under `/api/v1/auth`: `POST /register/farmer`, `POST /register/buyer`, `POST /login`, `POST /refresh`, `POST /logout`, `POST /logout-all`, `GET /sessions`, `DELETE /sessions/{session_id}`, `POST /password/change`, `POST /password/forgot`, `POST /password/reset`, `POST /email/verification/request`, and `POST /email/verification/confirm`.

Frontend routes: `/login`, `/register`, `/forgot-password`, `/reset-password`, `/check-email`, and `/verify-email`; account security/session controls are on `/profile`. Axios coordinates simultaneous refresh requests within one tab, retries each failed request at most once, excludes auth-entry endpoints, and clears memory state on terminal expiry. Cross-tab refresh coordination is not implemented; the backend safely detects replay but may revoke all sessions after a real race.

## Remaining production gates

- Select and configure SMTP or another provider adapter, then test real verification/reset delivery and bounce/failure handling.
- Configure HTTPS, `AUTH_COOKIE_SECURE=true`, `FRONTEND_BASE_URL`, and exact production CORS origins; exercise cookie and CSRF behavior through the deployed reverse proxy.
- Configure trusted proxy handling and review rate limits against legitimate users behind shared NATs and deployment traffic.
- Complete deployment security review, secret rotation procedures, monitoring/retention for hashed rate-limit buckets, and cross-tab session UX decision.
