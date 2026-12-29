# Authentication and Google OAuth completion

29 December 2026 IST — authentication feature development complete; core local operational authentication owner-verified, with remaining consolidated acceptance and production activation pending. The owner authorized the OAuth addition after Batch A/B corrections. Existing email/password identities, roles, records, rotating refresh sessions, readable CSRF cookie, HttpOnly refresh cookie, password hashing and verification/recovery policies are retained. The managed implementation session did not mutate a database or contact live providers; the owner subsequently completed guarded disposable migration, verification and live local acceptance as recorded below. No deployment was performed.

## Traditional authentication

- Existing separate Farmer/Buyer registration routes prohibit public administrator registration; verified, active account and correct credentials are required for password login. Generic rejection and recovery/resend responses avoid exposing account existence or verification state. HTTP 202 indicates request handling, not delivery.
- Existing verification and reset tokens are single-use and short-lived, with expiry/consumption and session revocation handled by the existing auth service. Branded account emails now have plaintext and multipart HTML with the same action links (24 hours verification, 30 minutes reset), no tracking images or new email types. SMTP uses authenticated STARTTLS; missing configuration fails before generating account actions, provider failures are logged by exception type without recipient/token. Actual SMTP verification email delivery is owner-confirmed.
- Default login is intentionally minimal: email, password, visibility control, recovery link, sign in, optional configured Google button and registration. Verification resend is contextual on check-email or generic failed-login guidance, not a standalone default-login control. No account existence disclosure from error responses.

## Google identity contract and migration

Server-controlled OAuth authorization code with PKCE (S256), expiring one-use browser-bound state and nonce, fixed Google endpoints, verified JWT signature/issuer/audience/expiry, verified email and stable subject identity. Provider credentials are backend-only; Google access/identity tokens are not retained as application session credentials. Standard OAuth callback code/state are consumed server-side; application credentials never appear in frontend URLs or localStorage. New users select only Farmer or Buyer, supply existing required profile information and receive the existing session only after account creation. Existing email collision never silently merges; link only with a verified existing non-admin account, password reauthentication and valid session, with matching Google email. No administrator OAuth. Google-only users have no fabricated password or email-based password-recovery enrollment. The conservative accepted email policy is Google-authoritative, validated Gmail or Workspace email; no redundant verification mail when policy is met.

Migration `014_google_oidc` follows `013_knowledge_catalogue` and must be applied only after exact target verification and explicit authorization. Existing password hashes/roles/relationships are preserved; password hash becomes nullable for Google-only accounts. Dedicated identity and short-lived flow/onboarding records enforce identity uniqueness; rollback must not discard linked/passwordless accounts. Application and migration integration acceptance are separate from syntax and mocked tests.

## Local Google Cloud and SMTP setup (owner-side only)

1. Use a dedicated KrishiNect project/client in [Google Auth Platform](https://console.cloud.google.com/auth/overview), not Converra credentials. In Branding supply app name **KrishiNect**, support email, developer contact, and accurate homepage/privacy URLs for eventual release. Audience: External/Testing as appropriate; add designated test Google accounts where required. Production publication, authorized domain and branding review are separate gates. Only `openid email profile`; no Gmail/Drive/Calendar access and no offline provider token needed.
2. In Clients create **Web application**. Register exact local redirect `http://127.0.0.1:5173/api/v1/auth/google/callback` (Vite forwards `/api` to loopback backend). For production use the actual approved origin, `https://<approved-host>/api/v1/auth/google/callback`, no trailing slash. This is a server code flow, not a GIS JavaScript SDK credential flow, so no JavaScript origin is required by this implementation. If the Cloud Console rejects a local URI, stop and reconcile the exact approved loopback origin throughout frontend, backend, CORS, cookie and client; do not mix localhost and 127.0.0.1. Do not use public callback tunnels or unrelated providers. See [Google OIDC documentation](https://developers.google.com/identity/openid-connect/openid-connect), [Audience](https://support.google.com/cloud/answer/15549945), [Branding](https://support.google.com/cloud/answer/15549049), and [button guidelines](https://developers.google.com/identity/branding-guidelines).
3. Configure only in an ignored local environment or process-local guarded startup prompt. Never paste actual secrets into chat. Local backend config example (placeholders only):

```dotenv
APP_ENV=test
AUTH_COOKIE_SECURE=false
FRONTEND_BASE_URL=http://127.0.0.1:5173
CORS_ORIGINS=["http://127.0.0.1:5173"]
EMAIL_PROVIDER=smtp
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=
GOOGLE_OAUTH_ENABLED=true
GOOGLE_OAUTH_CLIENT_ID=
GOOGLE_OAUTH_CLIENT_SECRET=
GOOGLE_OAUTH_REDIRECT_URI=http://127.0.0.1:5173/api/v1/auth/google/callback
```

Gmail SMTP is illustrative only if the owner chooses an authorized mailbox with supported app password; other approved authenticated STARTTLS providers work. Production requires verified sender, provider-specific DNS verification (e.g. SPF/DKIM/DMARC as applicable), accepted delivery limits, HTTPS origin and Secure cookies, secret injection and private trusted ingress. Do not use synthetic memory delivery as live SMTP proof. Google disabled is default, and traditional authentication remains independent.

## Guarded owner execution and acceptance evidence

From a fresh PowerShell terminal in repository root, with the existing authorized disposable server running and local backend stopped, run:

```powershell
Set-Location -LiteralPath 'D:\projects-personal\krishinect-smart-agriculture-platform'
.\scripts\migrate_disposable_auth_014.ps1 -ConfirmDisposableAuthMigration
& .\.venv\Scripts\python.exe -B .\scripts\read_batch_a_database.py --target disposable
.\scripts\verify_disposable_integration.ps1 -AuthenticationOnly
.\scripts\start_live_provider_acceptance.ps1 -ConfirmDisposableAcceptance -EnableSmtp -EnableGoogle
```

Type `MIGRATE-013-TO-014`, then `READ-ONLY` and `GOOGLE-TEST` at their respective prompts; enter only the dedicated password and approved SMTP / Google credentials privately. The migration script verifies the parsed and server identity, exact 013 parent and 014 head, closes mutation flags, does nothing if already at 014, and never targets development or production. Stop if migration/readback or the authentication-only run fails. The authentication-only option expects 28 distinct collected tests and one warning-strict pass; full release acceptance now expects 104 distinct tests over two complete passes (`verify_disposable_integration.ps1` without a switch). Add `-EnableNoncommercialWeather` only if that provider use has been approved. Separate frontend terminal: `Set-Location frontend; npm.cmd run dev -- --host 127.0.0.1 --port 5173`. Use `http://127.0.0.1:5173`, not localhost. The provider script avoids access logging of callback queries; production ingress must do the same. Do not share auth secrets or links.

- Backend warning-strict targeted suite: **34 passed in 10.61s** (`security_tests/test_google_oidc.py security_tests/test_auth_security.py`), including 20 new OIDC checks and 14 traditional/JWT/config/template checks. Previous 36 Batch A warning-strict tests overlap; do not sum as distinct. No provider contact. Owner-side guarded authentication integration subsequently passed all 28 cases, including the four OAuth lifecycle cases; see actual evidence below. Full release regression remains in consolidated acceptance.
- Frontend targeted suite: **22 passed / 2 files in 11.94s** (post-branding rerun; previous 22/22 in 5.90s) (`src/pages/auth/GoogleAuth.test.tsx src/pages/auth/authPages.test.tsx`); existing React Router and npm proxy notices. Default compact login, conditional Google button, password visibility, generic context-only verification link, role onboarding, safe callback/UI, linking and recovery tested. Combined TypeScript/lint/build invocation previously rejected by the managed execution boundary due to unsolicited Visual Studio telemetry; no bypass/retry of that command. Owner-side execution requires clearance for the legitimate local verification, not approval for unsolicited traffic.
- Core local live acceptance is owner-confirmed below. Remaining Buyer onboarding, linking/collision, repeat sign-in, session lifecycle and authorization checks are retained in consolidated acceptance. Real SMTP delivery, not just HTTP 202, was confirmed. Google button now uses the unmodified official light rectangular Sign in with Google image from the Google branding guidelines, saved at frontend/public/google-signin-light.png (SHA-256 in public/README.md). No new SDK or runtime remote asset request. Actual browser branding acceptance remains pending. The provider option remains disabled by default.
- Production skeleton remains unbuilt/unscanned; public activation requires approved provider credentials, exact callback, browser confirmation of official button branding, final migration verification, zero unresolved security/release blockers and consolidated acceptance.

## 29 December 2026 IST — owner-confirmed local operational acceptance

Authentication feature development is complete. The owner reported the guarded disposable authentication verification succeeded: PostgreSQL 18.4 / PostGIS 3.6.2, verified isolated target 127.0.0.1:55433 / krishinect_test_disposable / krishinect_test, repository mutation gate passed, 28/28 warning-strict tests passed in 24.78s with zero failures, skips or errors. The authentication-specific script requires the 014 migration head before execution; no repeat migration or targeted database suite is required for this frontend-only change.

Explicit owner-confirmed browser evidence:
- Live Google Farmer authentication and onboarding succeeded, opening the Farmer workspace.
- Actual SMTP verification email arrived.
- Email verification and traditional login succeeded, with Farmer dashboard redirection.
- Forgot Password functionality worked.

Duplicate registration with an existing email did not produce a verification email. The generic registration response is preserved intentionally; the common Check Email page now explains conditional delivery and presents prominent Sign In and Forgot Password links plus contextual verification resend. No backend, password, role, account or identity logic changed. Targeted frontend tests: 27/27 passed across two auth test files in 4.35s (five new cases for generic registration navigation, recovery links and resend). Existing React Router and npm notices remain non-blocking. Actual duplicate-registration UX browser retest is pending in consolidated acceptance.

Remaining Buyer traditional/Google onboarding, session persistence/rotation/revocation, explicit linking/collision, role and ownership authorization, and token rejection cases remain in C02; do not reopen authentication implementation absent a confirmed defect. Production OAuth/SMTP activation, approved HTTPS callback and credentials are D01/D02 deployment-readiness checks, not unfinished authentication development. Full type/lint/build and broad regression deferred to consolidated acceptance.
