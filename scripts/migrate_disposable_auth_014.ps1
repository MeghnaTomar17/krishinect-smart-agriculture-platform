# Owner-side, additive authentication migration ONLY on the authorized test database.
# No imports, fixtures, downgrades, production access, credential logging or secret files.
param([Parameter(Mandatory)][switch]$ConfirmDisposableAuthMigration)
$ErrorActionPreference = 'Stop'
if (-not $ConfirmDisposableAuthMigration) { throw 'Explicit approval of disposable migration is required.' }
if (Get-NetTCPConnection -State Listen -LocalPort 8000 -ErrorAction SilentlyContinue) { throw 'Stop the existing local API before attempting migration.' }
if ($env:PYTHONOPTIMIZE -and $env:PYTHONOPTIMIZE -ne '0') { throw 'Use a fresh shell without Python assertion optimization.' }
if ((Read-Host 'Type MIGRATE-013-TO-014 to approve only the additive disposable authentication revision') -ne 'MIGRATE-013-TO-014') { throw 'Migration cancelled; no connection attempted.' }

$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Repository virtual environment is missing.' }
$vars = @('TEST_DATABASE_URL','DATABASE_URL','APP_ENV','JWT_SECRET_KEY','AUTH_COOKIE_SECURE','FRONTEND_BASE_URL','CORS_ORIGINS','API_V1_PREFIX','EMAIL_PROVIDER','WEATHER_PROVIDER','GOOGLE_OAUTH_ENABLED','GOOGLE_OAUTH_CLIENT_ID','GOOGLE_OAUTH_CLIENT_SECRET','GOOGLE_OAUTH_REDIRECT_URI','KRISHINECT_ALLOW_TEST_DB_MUTATION','KRISHINECT_TEST_DB_DISPOSABLE')
function Clear-MigrationVars {
    foreach ($name in $vars) { Remove-Item -LiteralPath "Env:$name" -ErrorAction SilentlyContinue }
}
Clear-MigrationVars
$secret = $null
$ptr = [IntPtr]::Zero
$plain = $null
$encoded = $null
Push-Location (Join-Path $repo 'backend')
try {
    $secret = Read-Host 'Dedicated disposable krishinect_test password on port 55433' -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
    $plain = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    if ([string]::IsNullOrEmpty($plain)) { throw 'Dedicated test-role password required.' }
    $encoded = [Uri]::EscapeDataString($plain)
    $env:TEST_DATABASE_URL = "postgresql+asyncpg://krishinect_test:${encoded}@127.0.0.1:55433/krishinect_test_disposable"
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    $ptr = [IntPtr]::Zero
    $secret.Dispose()
    $secret = $null
    $plain = $null
    $encoded = $null
    $env:DATABASE_URL = 'postgresql+asyncpg://blocked:blocked@127.0.0.1:1/blocked'
    $env:APP_ENV = 'test'
    $env:JWT_SECRET_KEY = [Guid]::NewGuid().ToString('N') + [Guid]::NewGuid().ToString('N')
    $env:AUTH_COOKIE_SECURE = 'false'
    $env:FRONTEND_BASE_URL = 'http://127.0.0.1:5173'
    $env:CORS_ORIGINS = '["http://127.0.0.1:5173"]'
    $env:API_V1_PREFIX = '/api/v1'
    $env:EMAIL_PROVIDER = 'disabled'
    $env:WEATHER_PROVIDER = 'disabled'
    $env:GOOGLE_OAUTH_ENABLED = 'false'
    @'
import os
import psycopg2
from sqlalchemy.engine import make_url
from alembic.config import Config
from alembic.script import ScriptDirectory

FROM = '013_knowledge_catalogue'
TO = '014_google_oidc'
raw = os.environ['TEST_DATABASE_URL']
stage = 'parsed-target and revision preflight'

def check_identity():
    connection = psycopg2.connect(host=url.host, port=url.port, dbname=url.database, user=url.username,
        password=url.password, connect_timeout=5, options='-c default_transaction_read_only=on')
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_database(), current_user, host(inet_server_addr()), inet_server_port(), current_setting('server_version'), postgis_lib_version(), current_setting('transaction_read_only')")
            db, role, host, port, pg, gis, ro = cursor.fetchone()
            if (db, role, host, port, pg.split()[0], gis, ro) != ('krishinect_test_disposable','krishinect_test','127.0.0.1',55433,'18.4','3.6.2','on'):
                raise RuntimeError('Unexpected actual database identity')
            cursor.execute('SELECT version_num FROM alembic_version')
            revisions = cursor.fetchall()
            if revisions not in ([(FROM,)], [(TO,)]):
                raise RuntimeError('Unexpected database revision')
            return revisions[0][0]
    finally:
        connection.close()

try:
    url = make_url(raw)
    if (url.drivername, url.host, url.port, url.database, url.username) != (
        'postgresql+asyncpg','127.0.0.1',55433,'krishinect_test_disposable','krishinect_test'
    ) or not url.password or url.query:
        raise RuntimeError('Unexpected parsed database identity')
    cfg = Config('alembic.ini')
    scripts = ScriptDirectory.from_config(cfg)
    if scripts.get_heads() != [TO] or scripts.get_revision(TO).down_revision != FROM:
        raise RuntimeError('Unexpected Alembic head or parent revision')
    current = check_identity()
    print('Verified disposable identity: PostgreSQL 18.4 / PostGIS 3.6.2 / ' + current, flush=True)
    if current == TO:
        print('Already at 014_google_oidc; no migration or mutation performed.')
    else:
        stage = 'repository safety gate and effective configuration'
        os.environ['KRISHINECT_ALLOW_TEST_DB_MUTATION'] = '1'
        os.environ['KRISHINECT_TEST_DB_DISPOSABLE'] = 'YES'
        from app.core.database_safety import is_safe_test_database_configuration
        if not is_safe_test_database_configuration(test_database_url=raw, app_environment=os.environ['APP_ENV'],
            mutation_opt_in=os.environ['KRISHINECT_ALLOW_TEST_DB_MUTATION'],
            disposable_acknowledgement=os.environ['KRISHINECT_TEST_DB_DISPOSABLE']):
            raise RuntimeError('Repository mutation gate is closed')
        os.environ['DATABASE_URL'] = raw
        from app.core.config import get_settings
        settings = get_settings()
        sync = make_url(settings.sync_database_url)
        if settings.APP_ENV != 'test' or settings.DATABASE_URL != raw or settings.GOOGLE_OAUTH_ENABLED or (
            sync.drivername, sync.host, sync.port, sync.database, sync.username, sync.password, sync.query
        ) != ('postgresql+psycopg2', url.host, url.port, url.database, url.username, url.password, url.query):
            raise RuntimeError('Unexpected effective migration configuration')
        if check_identity() != FROM:
            raise RuntimeError('Pre-migration revision changed')
        print('Repository mutation gate passed: only 013_knowledge_catalogue -> 014_google_oidc authorized.', flush=True)
        stage = 'additive Alembic upgrade'
        from alembic import command
        command.upgrade(cfg, TO)
        stage = 'post-upgrade read-only identity and revision verification'
        if check_identity() != TO:
            raise RuntimeError('Unexpected post-migration revision')
        print('MIGRATION VERIFIED: 014_google_oidc, PostgreSQL 18.4 / PostGIS 3.6.2.')
except Exception as exc:
    raise SystemExit('STOP: ' + stage + ' failed (' + type(exc).__name__ + '); no credential values printed. Review before any retry.') from None
finally:
    for name in ('DATABASE_URL','TEST_DATABASE_URL','KRISHINECT_ALLOW_TEST_DB_MUTATION','KRISHINECT_TEST_DB_DISPOSABLE'):
        os.environ.pop(name, None)
'@ | & $python -B -
    if ($LASTEXITCODE -ne 0) { throw 'Migration verification failed; do not start acceptance until reviewed.' }
} finally {
    if ($ptr -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
    if ($null -ne $secret) { $secret.Dispose() }
    $plain = $null
    $encoded = $null
    Clear-MigrationVars
    Pop-Location
    Write-Host 'Process-local migration credentials and gates cleared.'
}
