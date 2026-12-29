# Owner-only private loopback acceptance of approved SMTP, Google and/or weather.
# Does not create fixtures, migrate, import, or seed any database.
param(
    [Parameter(Mandatory)][switch]$ConfirmDisposableAcceptance,
    [switch]$EnableSmtp,
    [switch]$EnableGoogle,
    [switch]$EnableNoncommercialWeather
)
$ErrorActionPreference = 'Stop'
if (-not $ConfirmDisposableAcceptance) { throw 'Explicit consent for disposable browser acceptance required.' }
if (-not ($EnableSmtp -or $EnableGoogle -or $EnableNoncommercialWeather)) { throw 'Choose the approved provider(s) explicitly.' }
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Repository virtual environment missing.' }
if (Get-NetTCPConnection -State Listen -LocalPort 8000 -ErrorAction SilentlyContinue) { throw 'Port 8000 occupied; identify the listener first.' }

$names = @('TEST_DATABASE_URL','DATABASE_URL','APP_ENV','EMAIL_PROVIDER','SMTP_HOST','SMTP_PORT','SMTP_USERNAME','SMTP_PASSWORD','SMTP_FROM_EMAIL','GOOGLE_OAUTH_ENABLED','GOOGLE_OAUTH_CLIENT_ID','GOOGLE_OAUTH_CLIENT_SECRET','GOOGLE_OAUTH_REDIRECT_URI','JWT_SECRET_KEY','AUTH_COOKIE_SECURE','FRONTEND_BASE_URL','CORS_ORIGINS','API_V1_PREFIX','ML_CROP_RECOMMENDATION_URL','ML_FERTILIZER_RECOMMENDATION_URL','ML_DISEASE_DETECTION_URL','ML_YIELD_PREDICTION_URL','ML_IRRIGATION_ENGINE_URL','ML_PRICE_FORECASTING_URL','WEATHER_PROVIDER','UPLOAD_DIR','KRISHINECT_ALLOW_TEST_DB_MUTATION','KRISHINECT_TEST_DB_DISPOSABLE')
function Clear-ProviderAcceptanceVars {
    foreach ($name in $names) { Remove-Item -LiteralPath "Env:$name" -ErrorAction SilentlyContinue }
}
function Read-PrivateValue($prompt) {
    $secret = Read-Host $prompt -AsSecureString
    $ptr = [IntPtr]::Zero
    try {
        $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
        [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    } finally {
        if ($ptr -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
        $secret.Dispose()
    }
}

Clear-ProviderAcceptanceVars
Push-Location (Join-Path $repo 'backend')
try {
    $encoded = [Uri]::EscapeDataString((Read-PrivateValue 'Dedicated disposable test-role password'))
    if (-not $encoded) { throw 'Dedicated password required.' }
    $env:TEST_DATABASE_URL = "postgresql+asyncpg://krishinect_test:${encoded}@127.0.0.1:55433/krishinect_test_disposable"
    $encoded = $null
    $env:DATABASE_URL = 'postgresql+asyncpg://blocked:blocked@127.0.0.1:1/blocked'
    $env:APP_ENV = 'test'
    $env:EMAIL_PROVIDER = 'disabled'
    $env:GOOGLE_OAUTH_ENABLED = 'false'
    $env:WEATHER_PROVIDER = 'disabled'
    $env:JWT_SECRET_KEY = [Guid]::NewGuid().ToString('N') + [Guid]::NewGuid().ToString('N')
    $env:AUTH_COOKIE_SECURE = 'false'
    $env:FRONTEND_BASE_URL = 'http://127.0.0.1:5173'
    $env:CORS_ORIGINS = '["http://127.0.0.1:5173"]'
    $env:API_V1_PREFIX = '/api/v1'
    $env:UPLOAD_DIR = Join-Path $env:TEMP ('krishinect-provider-acceptance-' + [Guid]::NewGuid().ToString('N'))
    $env:ML_CROP_RECOMMENDATION_URL = 'http://127.0.0.1:8001'
    $env:ML_FERTILIZER_RECOMMENDATION_URL = 'http://127.0.0.1:8002'
    $env:ML_DISEASE_DETECTION_URL = 'http://127.0.0.1:8003'
    $env:ML_YIELD_PREDICTION_URL = 'http://127.0.0.1:8004'
    $env:ML_IRRIGATION_ENGINE_URL = 'http://127.0.0.1:8005'
    $env:ML_PRICE_FORECASTING_URL = 'http://127.0.0.1:8006'
    @'
import os
import psycopg2
from sqlalchemy.engine import make_url

try:
    u = make_url(os.environ['TEST_DATABASE_URL'])
    if (u.drivername, u.host, u.port, u.database, u.username) != (
        'postgresql+asyncpg', '127.0.0.1', 55433, 'krishinect_test_disposable', 'krishinect_test'
    ) or u.query or not u.password:
        raise ValueError('Wrong parsed target')
    c = psycopg2.connect(host=u.host, port=u.port, dbname=u.database, user=u.username,
                         password=u.password, connect_timeout=5, options='-c default_transaction_read_only=on')
    try:
        with c.cursor() as cur:
            cur.execute("SELECT current_database(), current_user, host(inet_server_addr()), inet_server_port(), current_setting('server_version'), postgis_lib_version(), current_setting('transaction_read_only')")
            db, role, host, port, pg, gis, ro = cur.fetchone()
            if (db, role, host, port, pg.split()[0], gis, ro) != ('krishinect_test_disposable','krishinect_test','127.0.0.1',55433,'18.4','3.6.2','on'):
                raise ValueError('Wrong actual target')
            cur.execute('SELECT version_num FROM alembic_version')
            if cur.fetchall() != [('014_google_oidc',)]:
                raise ValueError('Wrong migration head; apply the separately approved 014 migration first')
            print('Verified disposable PostgreSQL 18.4 / PostGIS 3.6.2; migration 014_google_oidc')
    finally:
        c.close()
except Exception as exc:
    raise SystemExit('STOP: identity preflight failed: ' + type(exc).__name__) from None
'@ | & $python -B -
    if ($LASTEXITCODE -ne 0) { throw 'Identity verification failed; no backend startup.' }

    if ($EnableSmtp) {
        $env:SMTP_HOST = Read-Host 'Approved SMTP server hostname (STARTTLS)'
        $port = Read-Host 'Approved STARTTLS SMTP port [587]'
        $env:SMTP_PORT = if ([string]::IsNullOrWhiteSpace($port)) { '587' } else { $port }
        $env:SMTP_USERNAME = Read-PrivateValue 'Approved SMTP username'
        $env:SMTP_PASSWORD = Read-PrivateValue 'SMTP password or provider app password'
        $env:SMTP_FROM_EMAIL = Read-PrivateValue 'Approved sender email address'
        if ($env:SMTP_PORT -notmatch '^\d{1,5}$' -or [int]$env:SMTP_PORT -lt 1 -or [int]$env:SMTP_PORT -gt 65535) { throw 'Invalid SMTP port.' }
        foreach ($name in @('SMTP_HOST','SMTP_USERNAME','SMTP_PASSWORD','SMTP_FROM_EMAIL')) {
            if ([string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($name,'Process'))) { throw 'Incomplete SMTP configuration.' }
        }
        $env:EMAIL_PROVIDER = 'smtp'
    }
    if ($EnableGoogle) {
        Write-Host 'Google web-client authorized redirect URI: http://127.0.0.1:5173/api/v1/auth/google/callback'
        if ((Read-Host 'Type GOOGLE-TEST to confirm the approved OAuth web client and authorized test account(s)') -ne 'GOOGLE-TEST') { throw 'Google activation not confirmed.' }
        $env:GOOGLE_OAUTH_CLIENT_ID = Read-PrivateValue 'Approved Google OAuth web client ID'
        $env:GOOGLE_OAUTH_CLIENT_SECRET = Read-PrivateValue 'Approved Google OAuth client secret'
        if ([string]::IsNullOrWhiteSpace($env:GOOGLE_OAUTH_CLIENT_ID) -or [string]::IsNullOrWhiteSpace($env:GOOGLE_OAUTH_CLIENT_SECRET)) { throw 'Incomplete Google OAuth configuration.' }
        $env:GOOGLE_OAUTH_REDIRECT_URI = $env:FRONTEND_BASE_URL + $env:API_V1_PREFIX + '/auth/google/callback'
        $env:GOOGLE_OAUTH_ENABLED = 'true'
    }
    if ($EnableNoncommercialWeather) {
        if ((Read-Host 'Type NONCOMMERCIAL to confirm approved Open-Meteo free API use with disposable field coordinates') -ne 'NONCOMMERCIAL') { throw 'Weather activation not confirmed.' }
        $env:WEATHER_PROVIDER = 'open_meteo'
    }
    $env:DATABASE_URL = $env:TEST_DATABASE_URL
    $env:KRISHINECT_ALLOW_TEST_DB_MUTATION = '1'
    $env:KRISHINECT_TEST_DB_DISPOSABLE = 'YES'
    @'
import os
from app.core.config import get_settings
from app.core.database_safety import is_safe_test_database_configuration
from app.services.email_delivery import get_email_sender

try:
    raw = os.environ['TEST_DATABASE_URL']
    if not is_safe_test_database_configuration(
        test_database_url=raw, app_environment=os.environ['APP_ENV'],
        mutation_opt_in=os.environ['KRISHINECT_ALLOW_TEST_DB_MUTATION'],
        disposable_acknowledgement=os.environ['KRISHINECT_TEST_DB_DISPOSABLE']):
        raise RuntimeError('Repository safety gate closed')
    s = get_settings()
    if (s.DATABASE_URL != raw or s.APP_ENV != 'test' or s.AUTH_COOKIE_SECURE
        or s.FRONTEND_BASE_URL != 'http://127.0.0.1:5173' or s.CORS_ORIGINS != ['http://127.0.0.1:5173']
        or s.API_V1_PREFIX != '/api/v1' or s.UPLOAD_DIR != os.environ['UPLOAD_DIR']
        or s.EMAIL_PROVIDER != os.environ['EMAIL_PROVIDER'] or s.WEATHER_PROVIDER != os.environ['WEATHER_PROVIDER']
        or s.GOOGLE_OAUTH_ENABLED != (os.environ['GOOGLE_OAUTH_ENABLED'] == 'true')):
        raise RuntimeError('Unexpected effective settings')
    if s.EMAIL_PROVIDER == 'smtp':
        get_email_sender()  # Configuration only: no email, socket, or credential publication.
    if s.GOOGLE_OAUTH_ENABLED and (
        s.GOOGLE_OAUTH_CLIENT_ID != os.environ['GOOGLE_OAUTH_CLIENT_ID']
        or not s.GOOGLE_OAUTH_CLIENT_SECRET
        or s.GOOGLE_OAUTH_CLIENT_SECRET.get_secret_value() != os.environ['GOOGLE_OAUTH_CLIENT_SECRET']
        or s.GOOGLE_OAUTH_REDIRECT_URI != 'http://127.0.0.1:5173/api/v1/auth/google/callback'
    ):
        raise RuntimeError('Unexpected OAuth client/callback settings')
    print('Provider configuration preflight passed (no external connection or mail delivery yet).')
except Exception as exc:
    raise SystemExit('STOP: provider configuration preflight failed: ' + type(exc).__name__) from None
'@ | & $python -B -
    if ($LASTEXITCODE -ne 0) { throw 'Provider configuration verification failed; no backend startup.' }
    foreach ($name in @('TEST_DATABASE_URL','KRISHINECT_ALLOW_TEST_DB_MUTATION','KRISHINECT_TEST_DB_DISPOSABLE')) {
        Remove-Item -LiteralPath "Env:$name" -ErrorAction SilentlyContinue
    }
    Write-Host 'Starting verified loopback disposable backend. Test mutation opt-in flags closed. No synthetic fixtures created.'
    # Never print OAuth callback query strings (authorization code/state) in acceptance logs.
    & $python -B -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
    if ($LASTEXITCODE -ne 0) { throw 'Backend exited unsuccessfully.' }
} finally {
    $encoded = $null
    Clear-ProviderAcceptanceVars
    Pop-Location
    Write-Host 'Process-local acceptance credentials and flags cleared. Existing database records retained.'
}
