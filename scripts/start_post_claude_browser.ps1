# Owner-only, loopback browser acceptance. No migrations, cleanup or test reruns.
param([Parameter(Mandatory)][switch]$CreateAcceptanceFixtures)
$ErrorActionPreference = 'Stop'
if (-not $CreateAcceptanceFixtures) { throw 'Explicit consent for disposable fixture creation required.' }
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Repository virtual environment missing.' }
if (Get-NetTCPConnection -State Listen -LocalPort 8000 -ErrorAction SilentlyContinue) { throw 'Port 8000 occupied; identify the listener first.' }
$roles = @('FARMER_A','FARMER_B','BUYER','ADMIN')
$passwordVars = @($roles | ForEach-Object { "PC_${_}_PASSWORD" })
$gateVars = @('KRISHINECT_ALLOW_TEST_DB_MUTATION','KRISHINECT_TEST_DB_DISPOSABLE')
$vars = @('TEST_DATABASE_URL','DATABASE_URL','APP_ENV','EMAIL_PROVIDER','GOOGLE_OAUTH_ENABLED','GOOGLE_OAUTH_CLIENT_ID','GOOGLE_OAUTH_CLIENT_SECRET','GOOGLE_OAUTH_REDIRECT_URI','JWT_SECRET_KEY','AUTH_COOKIE_SECURE','FRONTEND_BASE_URL','CORS_ORIGINS','ML_CROP_RECOMMENDATION_URL','ML_FERTILIZER_RECOMMENDATION_URL','ML_DISEASE_DETECTION_URL','ML_YIELD_PREDICTION_URL','ML_IRRIGATION_ENGINE_URL','ML_PRICE_FORECASTING_URL','WEATHER_PROVIDER','UPLOAD_DIR') + $passwordVars + $gateVars
function Clear-LocalVars($names) {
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
Clear-LocalVars $vars
Push-Location (Join-Path $repo 'backend')
try {
    $encoded = [Uri]::EscapeDataString((Read-PrivateValue 'Dedicated test-role password on 55433'))
    if (-not $encoded) { throw 'Dedicated password required.' }
    $env:TEST_DATABASE_URL = "postgresql+asyncpg://krishinect_test:${encoded}@127.0.0.1:55433/krishinect_test_disposable"
    $encoded = $null
    $env:DATABASE_URL = 'postgresql+asyncpg://blocked:blocked@127.0.0.1:1/blocked'
    $env:APP_ENV = 'test'
    $env:EMAIL_PROVIDER = 'memory'
    $env:GOOGLE_OAUTH_ENABLED = 'false'
    $env:JWT_SECRET_KEY = [Guid]::NewGuid().ToString('N') + [Guid]::NewGuid().ToString('N')
    $env:AUTH_COOKIE_SECURE = 'false'
    $env:FRONTEND_BASE_URL = 'http://127.0.0.1:5173'
    $env:CORS_ORIGINS = '["http://127.0.0.1:5173"]'
    $env:ML_CROP_RECOMMENDATION_URL = 'http://127.0.0.1:8001'
    $env:ML_FERTILIZER_RECOMMENDATION_URL = 'http://127.0.0.1:8002'
    $env:ML_DISEASE_DETECTION_URL = 'http://127.0.0.1:8003'
    $env:ML_YIELD_PREDICTION_URL = 'http://127.0.0.1:8004'
    $env:ML_IRRIGATION_ENGINE_URL = 'http://127.0.0.1:8005'
    $env:ML_PRICE_FORECASTING_URL = 'http://127.0.0.1:8006'
    $env:WEATHER_PROVIDER = 'disabled'
    $env:UPLOAD_DIR = Join-Path $env:TEMP ('krishinect-post-claude-' + [Guid]::NewGuid().ToString('N'))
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
                raise ValueError('Wrong migration head')
            print('Verified disposable PostgreSQL 18.4 / PostGIS 3.6.2; migration 014_google_oidc')
    finally:
        c.close()
except Exception as exc:
    raise SystemExit('STOP: identity preflight failed: ' + type(exc).__name__) from None
'@ | & $python -
    if ($LASTEXITCODE -ne 0) { throw 'Identity verification failed; no fixture creation.' }
    $env:DATABASE_URL = $env:TEST_DATABASE_URL
    $env:KRISHINECT_ALLOW_TEST_DB_MUTATION = '1'
    $env:KRISHINECT_TEST_DB_DISPOSABLE = 'YES'
    foreach ($role in $roles) {
        Set-Item -LiteralPath "Env:PC_${role}_PASSWORD" -Value (Read-PrivateValue "New disposable $role password (distinct 12-72 ASCII characters)")
    }
    @'
import asyncio, csv, io, os, re, uuid
from datetime import date, timedelta
import httpx
from app.core.database_safety import is_safe_test_database_configuration

async def bootstrap():
    raw = os.environ['TEST_DATABASE_URL']
    if os.environ['DATABASE_URL'] != raw or not is_safe_test_database_configuration(
        test_database_url=raw, app_environment=os.environ['APP_ENV'],
        mutation_opt_in=os.environ['KRISHINECT_ALLOW_TEST_DB_MUTATION'],
        disposable_acknowledgement=os.environ['KRISHINECT_TEST_DB_DISPOSABLE']):
        raise RuntimeError('Repository safety gate closed')
    from app.core.config import get_settings
    from app.main import app
    from app.database.session import get_session_maker, dispose_engine
    from app.database.seed import seed_categories
    from app.services.admin_cli import promote
    from app.services.email_delivery import _memory_sender
    from app.services.mandi_import import import_prices
    from app.services.knowledge_service import ingest
    s = get_settings()
    if (s.DATABASE_URL != raw or s.APP_ENV != 'test' or s.EMAIL_PROVIDER != 'memory'
        or s.AUTH_COOKIE_SECURE or s.GOOGLE_OAUTH_ENABLED or s.API_V1_PREFIX != '/api/v1' or app.dependency_overrides
        or s.FRONTEND_BASE_URL != 'http://127.0.0.1:5173' or s.CORS_ORIGINS != ['http://127.0.0.1:5173']
        or s.ML_CROP_RECOMMENDATION_URL != 'http://127.0.0.1:8001'
        or s.ML_FERTILIZER_RECOMMENDATION_URL != 'http://127.0.0.1:8002'
        or s.ML_DISEASE_DETECTION_URL != 'http://127.0.0.1:8003'
        or s.ML_YIELD_PREDICTION_URL != 'http://127.0.0.1:8004'
        or s.ML_IRRIGATION_ENGINE_URL != 'http://127.0.0.1:8005'
        or s.ML_PRICE_FORECASTING_URL != 'http://127.0.0.1:8006'
        or s.WEATHER_PROVIDER != 'disabled' or s.UPLOAD_DIR != os.environ['UPLOAD_DIR']):
        raise RuntimeError('Unexpected effective settings')
    roles = ('farmer_a','farmer_b','buyer','admin')
    passwords = {r: os.environ.pop('PC_' + r.upper() + '_PASSWORD') for r in roles}
    if len(set(passwords.values())) != 4 or not all(12 <= len(p) <= 72 and p.isascii() for p in passwords.values()):
        raise ValueError('Distinct 12-72 ASCII passwords required')
    tag = uuid.uuid4().hex[:10]
    print('Disposable fixture tag:', tag, flush=True)
    try:
        async with get_session_maker()() as db:
            await seed_categories(db)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://127.0.0.1:8000') as client:
            for role in roles:
                email = f'pc-{role.replace("_", "-")}-{tag}@example.com'
                route = 'buyer' if role == 'buyer' else 'farmer'
                payload = dict(email=email, password=passwords[role], display_name=f'PC {role} {tag}')
                if route == 'farmer':
                    payload.update(state='Maharashtra', district='Pune')
                _memory_sender.messages.clear()
                r = await client.post('/api/v1/auth/register/' + route, json=payload)
                if r.status_code != 202 or len(_memory_sender.messages) != 1:
                    raise RuntimeError('Registration failed')
                match = re.search(r'[#?&]token=([A-Za-z0-9_-]+)', _memory_sender.messages[0].text)
                if not match:
                    raise RuntimeError('Confirmation token missing')
                r = await client.post('/api/v1/auth/email/verification/confirm', json={'token': match.group(1)})
                _memory_sender.messages.clear()
                if r.status_code != 204:
                    raise RuntimeError('Confirmation failed')
                print(f'{role}: {email}', flush=True)
        async with get_session_maker()() as db:
            await promote(db, f'pc-admin-{tag}@example.com')
            content = io.StringIO(newline='')
            w = csv.writer(content)
            w.writerow(['market_key','market_name','state','district','commodity','variety','price_date','unit','price_min','price_modal','price_max','latitude','longitude','location_source'])
            for key, age, price, lat in [('a',1,1100,18.52),('a',2,1000,18.52),('b',1,3100,18.62),('b',2,3000,18.62),('stale',12,5000,18.72)]:
                w.writerow([key, f'QA {tag} ' + ('Stale' if key == 'stale' else 'Twin'), 'Maharashtra', f'QA {tag}', 'wheat','Synthetic', (date.today()-timedelta(days=age)).isoformat(), 'quintal',price-10,price,price+10,lat,73.85,'Synthetic acceptance fixture'])
            run = await import_prices(db, content.getvalue().encode(), source=f'qa-browser-{tag}', licence='Synthetic test fixture; not real market data')
            if run.inserted_count != 5 or run.rejected_count:
                raise RuntimeError('Synthetic mandi import incomplete')
            await ingest(db, f'# Acceptance fixture\n\nkrishinectfixture{tag} is synthetic test text, not agricultural advice.', source_key=f'qa-browser-{tag}', title=f'QA {tag}', publisher='Synthetic browser acceptance', licence='Synthetic test fixture')
        print(f'Synthetic mandi district QA {tag}; knowledge query krishinectfixture{tag}', flush=True)
    finally:
        await dispose_engine()
try:
    asyncio.run(bootstrap())
except Exception as exc:
    raise SystemExit('STOP: fixture bootstrap failed: ' + type(exc).__name__) from None
'@ | & $python -
    if ($LASTEXITCODE -ne 0) { throw 'Bootstrap failed; identify any newly created fixtures by tag. Do not delete existing records.' }
    Clear-LocalVars ($passwordVars + $gateVars + @('TEST_DATABASE_URL'))
    Write-Host 'Starting loopback backend. Test mutation gates closed; verified disposable DATABASE_URL retained.'
    & $python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
    if ($LASTEXITCODE -ne 0) { throw 'Backend exited unsuccessfully.' }
} finally {
    $encoded = $null
    Clear-LocalVars $vars
    Pop-Location
    Write-Host 'Process-local credentials and mutation flags cleared; test fixtures and temporary uploads retained.'
}
