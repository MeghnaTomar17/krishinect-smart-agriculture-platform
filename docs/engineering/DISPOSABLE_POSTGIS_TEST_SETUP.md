# Disposable PostGIS integration test setup

This guide prepares a local, separately named disposable database for the backend integration suite. It documents commands only; none were executed while preparing it. Do not use the normal development database or its Compose volume as a test target. Use a dedicated local PostgreSQL instance/cluster and credentials with permission to create/drop the disposable database and install PostGIS.

## Requirements confirmed from this repository

- The integration fixture accepts only `TEST_DATABASE_URL` using the exact SQLAlchemy driver scheme `postgresql+asyncpg://`.
- The parsed URL must include a host, a valid optional port, and a database name whose case-insensitive text contains both `test` and `disposable`. The guard parses the URL with SQLAlchemy `make_url`; the database name is the parsed path component, not a substring search over the full URL. A port may be omitted (default PostgreSQL port); if present it must be 1–65535.
- The process environment must contain `APP_ENV=test`, `KRISHINECT_ALLOW_TEST_DB_MUTATION=1`, and `KRISHINECT_TEST_DB_DISPOSABLE=YES`. These values are case-sensitive exact matches.
- Settings also require a `JWT_SECRET_KEY` of at least 32 characters. Supply a local test-only value in the current session; do not commit it.
- Migration `001_initial` executes `CREATE EXTENSION IF NOT EXISTS postgis`. No other extension creation is present in the migrations. The project Compose image pins `postgis/postgis:16-3.4`, indicating PostgreSQL 16 with PostGIS 3.4 as the configured local version target. The repository does not declare a broader supported version range.
- Test migrations use Alembic `upgrade head`, through `run_migrations()` from the pytest session-autouse fixture. Alembic uses a synchronous PostgreSQL URL derived from the selected `TEST_DATABASE_URL` by replacing `postgresql+asyncpg://` with `postgresql://`.
- The suite command is `python -m pytest -q tests`, run from `backend/`.

## 1. Create the disposable database

Use a dedicated local PostgreSQL 16 / PostGIS 3.4 instance, separate from the ordinary development database. Open PowerShell in the repository root. Replace the host and administrative role placeholders with values for that dedicated instance. `psql` prompts for a password if the server requires one; do not put a real password in this guide or a committed file.

```powershell
psql --host '<dedicated-test-server-host>' --username '<database-admin-role>' --dbname postgres --command "CREATE DATABASE krishinect_test_disposable WITH TEMPLATE template0 ENCODING 'UTF8';"
```

This command creates only `krishinect_test_disposable`. Do not substitute `krishinect`, a production database, or another existing application database. If the name already exists, stop and identify its owner and contents; do not drop or reuse it automatically.

## 2. Enable and confirm PostGIS

Migration `001_initial` enables PostGIS itself, but the database role running migrations must have permission to create the extension. To prepare the database explicitly and check the installed extension version, target the disposable database by its exact name:

```powershell
psql --host '<dedicated-test-server-host>' --username '<database-admin-role>' --dbname krishinect_test_disposable --command "CREATE EXTENSION IF NOT EXISTS postgis;"
psql --host '<dedicated-test-server-host>' --username '<database-admin-role>' --dbname krishinect_test_disposable --command "SELECT current_database(), PostGIS_Full_Version();"
```

The expected database name is `krishinect_test_disposable`; the configured Compose version target is PostgreSQL 16 / PostGIS 3.4. The extension version query is informational. This guide does not claim other versions are supported by project configuration.

## 3. Set test-only variables in this PowerShell session

Use a dedicated test database role and the dedicated test server. The following commands set process-scoped values for this PowerShell session only. Replace the host, role, and password placeholder locally. URL-encode reserved characters in credentials when constructing a URL. Do not paste real credentials into source control, documentation, or chat.

```powershell
$env:TEST_DATABASE_URL = 'postgresql+asyncpg://<test-role>:<URL-encoded-password>@<dedicated-test-server-host>:5432/krishinect_test_disposable'
$env:APP_ENV = 'test'
$env:KRISHINECT_ALLOW_TEST_DB_MUTATION = '1'
$env:KRISHINECT_TEST_DB_DISPOSABLE = 'YES'
$env:JWT_SECRET_KEY = '<local-test-only-secret-at-least-32-characters>'
```

Do not set `DATABASE_URL` for this purpose. The pytest fixture reads `TEST_DATABASE_URL`, validates it, and assigns that URL to `DATABASE_URL` internally only after the safety gate succeeds. Before loading settings, a closed gate replaces `DATABASE_URL` with an unreachable sentinel URL so a `.env` development URL cannot be used as fallback.

You can check that the non-secret flags are set without printing the database URL or secret:

```powershell
@('TEST_DATABASE_URL','APP_ENV','KRISHINECT_ALLOW_TEST_DB_MUTATION','KRISHINECT_TEST_DB_DISPOSABLE','JWT_SECRET_KEY') | ForEach-Object {
  $value = [Environment]::GetEnvironmentVariable($_)
  "$_ present=$([bool]$value)"
}
```

Presence alone does not validate that the URL targets the disposable database. Before running tests, inspect the target locally without echoing the URL and confirm its parsed database name is exactly `krishinect_test_disposable` and its host is the dedicated test instance.

## 4. Run the integration suite (this applies migrations)

From the repository root:

```powershell
Push-Location backend
try {
  python -m pytest -q tests
} finally {
  Pop-Location
}
```

The `apply_migrations` session-autouse fixture runs `alembic upgrade head` against the validated disposable target before tests. This is the migration step; there is no separate migration command in this guide. Migration state persists in that disposable database after the suite. Each test's `isolated_test_session` opens a transaction, binds the test session to it, uses savepoints for application commits, then rolls the outer transaction back during teardown. API tests override the database dependency to use that session. This isolates test data, but it does not roll back Alembic migrations.

Without all four database-gate values (URL plus the three exact opt-ins), the session fixture skips before `run_migrations()`. The fixture never reads the ordinary `DATABASE_URL` as its test target and replaces it with an unreachable sentinel before settings/application imports if validation fails. A malformed or nonmatching URL therefore skips instead of falling back. Never weaken or bypass this gate.

## 5. Remove the disposable database (explicit confirmation required)

Only after tests are complete, verify again that the target is the exact disposable database on the dedicated test server. Closing application/test connections may be necessary. This command irreversibly removes that named database. It prompts for the exact phrase before invoking `DROP DATABASE`:

```powershell
$typedConfirmation = Read-Host 'Type DROP krishinect_test_disposable to permanently remove only the disposable test database'
if ($typedConfirmation -ceq 'DROP krishinect_test_disposable') {
  psql --host '<dedicated-test-server-host>' --username '<database-admin-role>' --dbname postgres --command "DROP DATABASE krishinect_test_disposable;"
} else {
  'Confirmation did not match; no database deletion command was run.'
}
```

Before confirming, independently verify the server host and database name. Do not replace the literal database name with a wildcard, variable expansion, or a broad cleanup operation. Do not run this if there is any uncertainty about the target.

Afterward, clear only the test variables from the current PowerShell process if desired:

```powershell
Remove-Item Env:TEST_DATABASE_URL, Env:APP_ENV, Env:KRISHINECT_ALLOW_TEST_DB_MUTATION, Env:KRISHINECT_TEST_DB_DISPOSABLE, Env:JWT_SECRET_KEY -ErrorAction SilentlyContinue
```

This removes environment variables from the current shell only; it does not modify `.env`.
