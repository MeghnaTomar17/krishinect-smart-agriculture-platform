# R01 owner-only real-account browser acceptance

**Accepted on owner-reported functional B01-B09, 27 December 2026 IST.** Both expanded 59-case integration runs also passed. The following runbook is retained for future authorized reruns only; the final observed acceptance and evidence limits are in section 6. Use only the owner local PowerShell and approved isolated target; do not use development DB, Docker Compose, port 55432 or existing development accounts. No credentials, cookies, JWTs or verification tokens in evidence.

## 0. Restart after the reload fix

Stop only the owner-started foreground frontend/backend/ML processes with Ctrl+C in their original terminals. Do not stop the disposable PostgreSQL server or any unidentified process. Close the disposable browser profiles (or clear site data for http://127.0.0.1:5173 only in those test profiles); their earlier sessions may have been revoked by refresh reuse. Use new disposable identities from step 2 and fresh login. Do not clear data in a normal profile used for other applications. Restart all four processes with the explicit commands below; no changes to saved models, database settings or authentication safeguards. Keep React StrictMode enabled. The backend's effective settings are asserted in step 2; if they do not match, stop, do not weaken cookies.

## 1. Start the real services
Open four dedicated PowerShell terminals. First verify ports 8000, 8001, 8002, 5173 are free. If any listener exists, stop and investigate; never stop an unidentified process.

```powershell
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
    Where-Object LocalPort -in @(8000,8001,8002,5173) |
    Select-Object LocalAddress,LocalPort,OwningProcess
```

Terminal 1 (M01):

```powershell
Set-Location 'D:\projects-personal\krishinect-smart-agriculture-platform\ml-services\crop-recommendation'
$env:PYTHONPATH = (Join-Path $PWD 'src')
$env:CROP_MODEL_ARTIFACT_DIR = (Join-Path $PWD 'artifacts/crop-recommendation')
if ((Get-FileHash -LiteralPath (Join-Path $env:CROP_MODEL_ARTIFACT_DIR 'model.joblib') -Algorithm SHA256).Hash -ne 'CA088012F1A7D7CA19C1C4D4066CA100E6D6004C8296AEef4F30B3B46184311E') { throw 'M01 artifact mismatch' }
..\..\.venv\Scripts\python.exe -m uvicorn crop_recommendation.api.app:app --host 127.0.0.1 --port 8001
```

Terminal 2 (M02):

```powershell
Set-Location 'D:\projects-personal\krishinect-smart-agriculture-platform\ml-services\fertilizer-recommendation'
if ((Get-FileHash -LiteralPath 'artifacts/final_model/fertilizer_recommendation_pipeline.joblib' -Algorithm SHA256).Hash -ne 'D4B13B0453A3949415948671CEA4E7D888A4FB8B47D8311A39F120C7DB542850') { throw 'M02 artifact mismatch' }
..\..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```

Terminal 3: wait for both model loads and check readiness. Stop if not ready.

```powershell
Invoke-RestMethod 'http://127.0.0.1:8001/health/ready'
Invoke-RestMethod 'http://127.0.0.1:8002/health'
```

## 2. Safely start real backend and bootstrap disposable accounts

Run this whole block in Terminal 3. Prompt for the dedicated test role DB password and two **distinct** temporary account passwords (12-72 ASCII characters). The read-only identity probe validates the exact parsed and actual target, PostgreSQL/PostGIS and already-applied migration before any mutation. Accounts are created via real registration and confirmation handlers with the existing test-only in-memory sender, not inserted via SQL or mocked. External email delivery is not being verified. Passwords/tokens are not printed; record only the two generated email addresses privately. Categories are seeded only on the verified test DB.

```powershell
Set-Location 'D:\projects-personal\krishinect-smart-agriculture-platform\backend'
try {
    $secure = Read-Host 'Dedicated test role password for port 55433' -AsSecureString
    $encoded = [uri]::EscapeDataString([Net.NetworkCredential]::new('', $secure).Password)
    $env:TEST_DATABASE_URL = "postgresql+asyncpg://krishinect_test:${encoded}@127.0.0.1:55433/krishinect_test_disposable"
    $env:DATABASE_URL = $env:TEST_DATABASE_URL
    Remove-Variable secure, encoded
    $env:APP_ENV = 'test'
    $env:KRISHINECT_ALLOW_TEST_DB_MUTATION = '1'
    $env:KRISHINECT_TEST_DB_DISPOSABLE = 'YES'
    $env:EMAIL_PROVIDER = 'memory'
    $env:JWT_SECRET_KEY = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
    $env:AUTH_COOKIE_SECURE = 'false'
    $env:FRONTEND_BASE_URL = 'http://127.0.0.1:5173'
    $env:CORS_ORIGINS = '["http://127.0.0.1:5173"]'
    $env:ML_CROP_RECOMMENDATION_URL = 'http://127.0.0.1:8001'
    $env:ML_FERTILIZER_RECOMMENDATION_URL = 'http://127.0.0.1:8002'
    $env:WEATHER_PROVIDER = 'disabled'
    $env:UPLOAD_DIR = Join-Path $env:TEMP ('krishinect-r01-browser-' + [guid]::NewGuid().ToString('N'))
    $env:R01_FARMER_PASSWORD = [Net.NetworkCredential]::new('', (Read-Host 'New disposable farmer password' -AsSecureString)).Password
    $env:R01_BUYER_PASSWORD = [Net.NetworkCredential]::new('', (Read-Host 'New disposable buyer password' -AsSecureString)).Password
@'
import asyncio, os, re, sys, uuid
import httpx
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from app.core.database_safety import is_safe_test_database_configuration

def validate():
    raw = os.environ['TEST_DATABASE_URL']
    url = make_url(raw)
    expected = ('postgresql+asyncpg','127.0.0.1',55433,'krishinect_test','krishinect_test_disposable')
    if (url.drivername,url.host,url.port,url.username,url.database) != expected or url.query or not url.password:
        raise RuntimeError('Unexpected parsed target')
    if os.environ.get('DATABASE_URL') != raw or not is_safe_test_database_configuration(
        test_database_url=raw, app_environment=os.environ.get('APP_ENV'),
        mutation_opt_in=os.environ.get('KRISHINECT_ALLOW_TEST_DB_MUTATION'),
        disposable_acknowledgement=os.environ.get('KRISHINECT_TEST_DB_DISPOSABLE')):
        raise RuntimeError('Safety gate closed')
    engine = create_engine(url.set(drivername='postgresql+psycopg2'),hide_parameters=True,
                           connect_args={'connect_timeout':5,'options':'-c default_transaction_read_only=on'})
    try:
        with engine.connect() as conn:
            row = conn.execute(text("SELECT current_database(), current_user, host(inet_server_addr()), inet_server_port(), current_setting('server_version'), PostGIS_Lib_Version()")).one()
            if tuple(row[:4]) != ('krishinect_test_disposable','krishinect_test','127.0.0.1',55433) or str(row[4]).split()[0] != '18.4' or row[5] != '3.6.2':
                raise RuntimeError('Unexpected actual identity')
            if conn.execute(text("SELECT version_num FROM alembic_version")).scalars().all() != ['004_auth_lifecycle']:
                raise RuntimeError('Unexpected existing migration head')
            print('Verified disposable identity:', *row, flush=True)
    finally:
        engine.dispose()

async def bootstrap():
    from app.main import app
    from app.core.config import get_settings
    from app.database.session import get_session_maker, dispose_engine
    from app.database.seed import seed_categories
    from app.services.email_delivery import _memory_sender
    settings = get_settings()
    if settings.DATABASE_URL != os.environ['TEST_DATABASE_URL'] or settings.APP_ENV != 'test' or settings.EMAIL_PROVIDER != 'memory' or app.dependency_overrides:
        raise RuntimeError('Unexpected effective app configuration')
    if (settings.AUTH_COOKIE_SECURE or settings.API_V1_PREFIX != '/api/v1'
        or settings.FRONTEND_BASE_URL != 'http://127.0.0.1:5173'
        or settings.CORS_ORIGINS != ['http://127.0.0.1:5173']
        or settings.ML_CROP_RECOMMENDATION_URL != 'http://127.0.0.1:8001'
        or settings.ML_FERTILIZER_RECOMMENDATION_URL != 'http://127.0.0.1:8002'):
        raise RuntimeError('Unexpected effective loopback acceptance configuration')
    print('Effective acceptance settings: APP_ENV=test, AUTH_COOKIE_SECURE=false, API=/api/v1, frontend=http://127.0.0.1:5173, model endpoints=127.0.0.1:8001/8002', flush=True)
    passwords = {r:os.environ.pop(f'R01_{r.upper()}_PASSWORD') for r in ('farmer','buyer')}
    if not all(12 <= len(p) <= 72 and p.isascii() for p in passwords.values()) or passwords['farmer'] == passwords['buyer']:
        raise RuntimeError('Use distinct 12-72 character ASCII passwords')
    tag = uuid.uuid4().hex[:10]
    try:
        async with get_session_maker()() as db:
            await seed_categories(db)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://127.0.0.1:8000') as client:
            for role in ('farmer','buyer'):
                email = f'r01-{role}-{tag}@example.com'
                payload = {'email':email,'password':passwords[role],'display_name':f'R01 {role} {tag}'}
                if role == 'farmer':
                    payload.update(state='Maharashtra',district='Pune')
                _memory_sender.messages.clear()
                r = await client.post(f'/api/v1/auth/register/{role}',json=payload)
                if r.status_code != 202 or len(_memory_sender.messages) != 1:
                    raise RuntimeError('Registration failed')
                match = re.search(r'[#?&]token=([A-Za-z0-9_-]+)',_memory_sender.messages[0].text)
                if not match:
                    raise RuntimeError('Confirmation token missing')
                r = await client.post('/api/v1/auth/email/verification/confirm',json={'token':match.group(1)})
                _memory_sender.messages.clear()
                if r.status_code != 204:
                    raise RuntimeError('Email confirmation failed')
                print(f'Verified disposable {role} email: {email}',flush=True)
    finally:
        await dispose_engine()
    return app

try:
    validate()
    app = asyncio.run(bootstrap())
except Exception as exc:
    print('STOP: isolated verification/bootstrap failed:',type(exc).__name__,file=sys.stderr)
    sys.exit(1)
import uvicorn
uvicorn.run(app,host='127.0.0.1',port=8000)
'@ | ..\.venv\Scripts\python.exe -
    if ($LASTEXITCODE -ne 0) { throw 'Backend startup failed; stop.' }
} finally {
    Remove-Item Env:TEST_DATABASE_URL,Env:DATABASE_URL,Env:APP_ENV,Env:KRISHINECT_ALLOW_TEST_DB_MUTATION,Env:KRISHINECT_TEST_DB_DISPOSABLE,Env:EMAIL_PROVIDER,Env:JWT_SECRET_KEY,Env:AUTH_COOKIE_SECURE,Env:FRONTEND_BASE_URL,Env:CORS_ORIGINS,Env:ML_CROP_RECOMMENDATION_URL,Env:ML_FERTILIZER_RECOMMENDATION_URL,Env:WEATHER_PROVIDER,Env:UPLOAD_DIR,Env:R01_FARMER_PASSWORD,Env:R01_BUYER_PASSWORD -ErrorAction SilentlyContinue
}
```

Proceed only if exact identity and both verified account emails printed. If any command fails, stop and report the actual failure rather than changing database target or bypassing gates. No automatic cleanup of data or DB.

## 3. Launch frontend and check both roles

Terminal 4:

```powershell
Set-Location 'D:\projects-personal\krishinect-smart-agriculture-platform\frontend'
Invoke-RestMethod 'http://127.0.0.1:8000/health'
$env:VITE_API_URL = 'http://127.0.0.1:5173'
try { npm run dev } finally { Remove-Item Env:VITE_API_URL -ErrorAction SilentlyContinue }
```

Open http://127.0.0.1:5173/login in two independent browser profiles (normal and InPrivate; two InPrivate windows can share cookies). Health is liveness only; real login and /users/me provide DB-backed smoke evidence. Use only the new test accounts.

| ID | Action | Expected |
|---|---|---|
| B01 | Farmer login, reload | Correct dashboard; login, /users/me, refresh succeed. |
| B02 | Buyer login in separate profile, reload | Correct dashboard and identity, no session crossover. |
| B03 | Farmer creates unique Wheat test listing at /marketplace/create; visits /marketplace/mine | Persisted listing, owner can edit. |
| B04 | Buyer finds listing at /marketplace, opens details and contacts seller; tries create/edit URL | Listing visible, farmer routes denied. |
| B05 | Exchange one unique message each way, inspect /messages and /notifications | Both participants see their messages; notification/read status updates. |
| B06 | Farmer submits both model forms using data below | Both backend requests 200; corresponding real ML service logs POST /predict 200; rendered result. |
| B07 | Buyer visits /crop-recommendation and /fertilizer-recommendation; direct POST check below | Pages denied; both direct authenticated calls 403, no upstream requests. |
| B08 | Logout both; reload protected routes; anonymous POST check below | Redirect to login; both direct calls 401, no upstream requests. |
| B09 | Farmer re-login, open /marketplace/mine | Listing persisted; fresh session works. |

M01 inputs: N=90, P=42, K=43, temperature=25.6, humidity=82, pH=6.5, rainfall=203.
M02 inputs: Satara, Dark Brown, Wheat, N=100, P=45, K=45, pH=6.5, rainfall=500, temperature=15.
Record actual label, confidence, version and HTTP statuses; do not assume a result.

Buyer and anonymous direct API checks: paste the following in DevTools Console on the local Vite app only. First use mode='buyer' while logged in as the buyer; then mode='anonymous' after logout. It uses the existing application's in-memory token and does not print it. If no buyer token or incorrect role, stop and do not count the check. No HAR export containing auth headers.

```javascript
(async () => {
  const mode = 'buyer'; // change to 'anonymous' after logout
  const { getAuthToken } = await import('/src/services/api.ts');
  const token = getAuthToken();
  if (mode === 'buyer' && !token) throw Error('No live buyer token');
  if (mode === 'anonymous' && token) throw Error('Still authenticated');
  const headers = {'Content-Type':'application/json'};
  if (mode === 'buyer') headers.Authorization = 'Bearer '+token;
  const cases = [
    ['crop-recommendation',{N:90,P:42,K:43,temperature:25.6,humidity:82,ph:6.5,rainfall:203}],
    ['fertilizer-recommendation',{District_Name:'Satara',Soil_color:'Dark Brown',Crop:'Wheat',Nitrogen:100,Phosphorus:45,Potassium:45,pH:6.5,Rainfall:500,Temperature:15}]
  ];
  if (mode === 'buyer') {
    const me = await fetch('/api/v1/users/me',{headers});
    if (!me.ok || (await me.json()).role !== 'buyer') throw Error('Not a verified buyer');
  }
  for (const [path,body] of cases) {
    const r = await fetch('/api/v1/'+path,{method:'POST',headers,body:JSON.stringify(body),credentials:mode==='anonymous'?'omit':'same-origin'});
    console.log(mode,path,r.status,r.status===(mode==='buyer'?403:401)?'PASS':'FAIL');
  }
})();
```

## 4. Reload/cookie acceptance supplement (mandatory for B01, B02 and B08)

For each independently isolated farmer/buyer browser profile:

1. Open DevTools Network, enable Preserve log, filter by /api/v1/auth and /api/v1/users/me. Sign in using the new disposable account.
2. Inspect the login response: HTTP 200 and two Set-Cookie headers. Only record cookie **names/attributes**, never values. For this HTTP test origin, krishinect_refresh must be HttpOnly, SameSite=Lax, Path=/api/v1/auth, host-only (no Domain attribute), non-Secure and have positive Max-Age. krishinect_csrf must be readable by JavaScript, SameSite=Lax, Path=/, host-only, non-Secure. Confirm both appear in DevTools Application/Storage for 127.0.0.1. Production HTTPS uses Secure __Host- cookies with Path=/; do not alter that configuration.
3. Reload (Ctrl+R) on the dashboard. Exactly one POST /api/v1/auth/refresh should finish with 200. In request headers confirm the refresh cookie and X-CSRF-Token are present (do not copy values). Check the response replaces both cookies; GET /api/v1/users/me returns 200 with the same role. No 401 or second competing refresh on this reload. Repeat two more times per profile.
4. Try the opposite protected dashboard/ML route; retain the correct role and deny unauthorized requests. Keep each account isolated in its own browser profile; this regression specifically verifies one page's StrictMode bootstrap and overlapping requests, not overlapping refreshes across tabs sharing one cookie jar.
5. Logout. Confirm 204 and cookie expiration/removal, then reload a protected page: login redirect and no authenticated /users/me. A subsequent unauthenticated refresh may legitimately return 401; no retry loop. Re-login and verify the role and persistence again.
6. If reload still fails: report whether login cookie attributes matched, whether both cookies were stored, whether the refresh request included cookie and CSRF header (presence only), exact ordered statuses and refresh request count, whether the Network request URL is 127.0.0.1:5173/api/v1/auth/refresh, and effective settings line from startup. Never export a raw HAR or screenshot of token values. A missing refresh cookie would point to transport/configuration rather than the reproduced duplicate-refresh defect.

## 5. Report and stop

Record B01-B09 PASS/FAIL/BLOCKED, the real prediction label/confidence/version for each service, service log evidence, and authorization statuses. Redact credentials, verification tokens, JWTs and cookies. Stop only the four owner-started foreground processes with Ctrl+C in their own terminals. Leave disposable DB and acceptance data intact. Final owner acceptance is documented below. The 59-case warning-strict integration suite passed twice; retain the guarded EXECUTION_PLAN.md commands for future applicable reruns only. No R02 or push.

## 6. Final owner-reported acceptance (27 December 2026 IST)

The owner confirmed the complete B01-B09 sequence successful after refresh coordination was corrected. The following table identifies what was reported, without reconstructing missing network logs.

| ID | Owner-reported result | Evidence recorded |
|---|---|---|
| B01 | PASS | Farmer login and persisted session after reload. |
| B02 | PASS | Buyer login and persisted session after reload; role isolation confirmed. |
| B03 | PASS | Marketplace listing creation and persistence. |
| B04 | PASS | Buyer listing discovery and role isolation. |
| B05 | PASS | Messaging and notifications. |
| B06 | PASS (functional rendered predictions) | Actual rendered M01 Rice, 69.7%, version 1.0.0; M02 19:19:19 NPK, 55.3%, version 1.0.0. Separate contemporaneous service-log HTTP 200 correlation was not explicitly supplied; not claimed. |
| B07 | PASS | Buyer prediction calls correctly return HTTP 403; role isolation. |
| B08 | PASS | Logout and anonymous prediction calls correctly return HTTP 401. |
| B09 | PASS | Fresh login and listing persistence. |

Owner confirms 106 security, 59 integration (twice), 45 frontend, 13 M01, 7 M02: 230 distinct passing automated tests, zero failures/skips/blocked, plus 12 previous live smoke checks. Raw service logs, cookie-header captures, exact request counts or timings and complete responsive/keyboard/contrast evidence were not separately provided. Independent browser reproduction in agent environment not claimed. No simultaneous multi-tab refresh claim. The UI-01/02 contrast and UI-03 independent sidebar scroll observations are tracked in FRONTEND_DESIGN_AND_UX_MASTER.md; G1 core stability is accepted on owner confirmation, not a certification of comprehensive UX or production readiness. No R02/push.
