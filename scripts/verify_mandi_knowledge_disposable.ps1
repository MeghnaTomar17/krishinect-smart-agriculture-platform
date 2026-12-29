# Owner-side Mandi and Knowledge acceptance on the isolated test database only.
# The database password is entered through a secure prompt and never printed.
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
$priceFile = 'D:\workspace\krishinect-operational-mandi\agmarknet_latest.csv'
$locationFile = 'D:\workspace\krishinect-operational-mandi\market_locations_pilot.csv'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Repository virtual environment is missing.' }
foreach ($path in @($priceFile, $locationFile, (Join-Path $repo 'backend\knowledge\starter_corpus.json'))) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Required acceptance input is missing: $path" }
}
if (Get-NetTCPConnection -State Listen -LocalPort 55433 -ErrorAction SilentlyContinue) {
    # The exact endpoint is verified below; an occupied port is not enough.
    Write-Host 'Port 55433 is listening; verifying the exact database identity before any writes.'
}

$secret = $null
$bstr = [IntPtr]::Zero
try {
    $secret = Read-Host 'Password for disposable krishinect_test on 127.0.0.1:55433' -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
    $plain = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    if ([string]::IsNullOrEmpty($plain)) { throw 'A disposable test-role password is required.' }
    $encoded = [Uri]::EscapeDataString($plain)
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    $bstr = [IntPtr]::Zero
    $plain = $null
    $secret.Dispose()
    $secret = $null

    $url = "postgresql+asyncpg://krishinect_test:$encoded@127.0.0.1:55433/krishinect_test_disposable"
    $encoded = $null
    $env:TEST_DATABASE_URL = $url
    $env:DATABASE_URL = $url
    $env:APP_ENV = 'test'
    $env:KRISHINECT_ALLOW_TEST_DB_MUTATION = '1'
    $env:KRISHINECT_TEST_DB_DISPOSABLE = 'YES'

    Push-Location (Join-Path $repo 'backend')
    try {
        @'
import os
import psycopg2
from sqlalchemy.engine import make_url
from app.core.database_safety import is_safe_test_database_configuration

raw = os.environ['TEST_DATABASE_URL']
url = make_url(raw)
if (url.drivername, url.host, url.port, url.database, url.username, bool(url.password), bool(url.query)) != (
    'postgresql+asyncpg', '127.0.0.1', 55433, 'krishinect_test_disposable', 'krishinect_test', True, False
):
    raise SystemExit('STOP: parsed DB identity did not match the disposable target')
if os.environ['DATABASE_URL'] != raw or not is_safe_test_database_configuration(
    test_database_url=raw,
    app_environment=os.environ['APP_ENV'],
    mutation_opt_in=os.environ['KRISHINECT_ALLOW_TEST_DB_MUTATION'],
    disposable_acknowledgement=os.environ['KRISHINECT_TEST_DB_DISPOSABLE'],
):
    raise SystemExit('STOP: repository database mutation gate rejected the target')
conn = psycopg2.connect(host=url.host, port=url.port, dbname=url.database, user=url.username,
                        password=url.password, connect_timeout=5,
                        options='-c default_transaction_read_only=on')
try:
    with conn.cursor() as cur:
        cur.execute('''SELECT current_database(), current_user, host(inet_server_addr()), inet_server_port(),
            current_setting('server_version'), postgis_lib_version(), current_setting('transaction_read_only')''')
        identity = cur.fetchone()
        if identity != ('krishinect_test_disposable', 'krishinect_test', '127.0.0.1', 55433, '18.4', '3.6.2', 'on'):
            raise SystemExit('STOP: connected DB identity did not match the authorized disposable target')
        cur.execute('SELECT version_num FROM alembic_version')
        if cur.fetchall() != [('013_knowledge_catalogue',)]:
            raise SystemExit('STOP: disposable database is not at migration 013_knowledge_catalogue')
        print('Read-only identity verified: PostgreSQL 18.4 / PostGIS 3.6.2 / 013_knowledge_catalogue')
finally:
    conn.close()
'@ | & $python -
        if ($LASTEXITCODE -ne 0) { throw 'Database identity preflight failed; no imports were run.' }

        & $python -m app.database.seed --categories
        if ($LASTEXITCODE -ne 0) { throw 'Category seeding failed.' }

        foreach ($pass in 1, 2) {
            Write-Host "AGMARKNET import pass $pass of 2"
            & $python -m app.services.agmarknet_sync --file $priceFile --unit quintal --expand-commodities --locations-file $locationFile
            if ($LASTEXITCODE -ne 0) { throw "AGMARKNET pass $pass failed." }
        }

        foreach ($pass in 1, 2) {
            Write-Host "Knowledge manifest import pass $pass of 2"
            & $python -m app.services.knowledge_bundle --file knowledge/starter_corpus.json --approve
            if ($LASTEXITCODE -ne 0) { throw "Knowledge import pass $pass failed." }
        }

        @'
import asyncio
from sqlalchemy import text
from app.database.session import get_session_maker

QUERIES = {
    'coverage': '''SELECT
        (SELECT count(*) FROM mandi_prices) AS observations,
        (SELECT count(*) FROM crop_categories) AS commodities,
        (SELECT count(*) FROM crop_categories WHERE mandi_only) AS mandi_only_commodities,
        (SELECT count(*) FROM mandi_markets) AS markets,
        (SELECT count(DISTINCT state) FROM mandi_markets) AS states_uts,
        (SELECT count(DISTINCT (state, district)) FROM mandi_markets WHERE district IS NOT NULL) AS districts,
        (SELECT count(*) FROM mandi_markets WHERE location IS NOT NULL) AS located_markets,
        (SELECT count(*) FROM mandi_prices p JOIN mandi_markets m ON m.id=p.market_id WHERE m.location IS NOT NULL) AS located_observations,
        (SELECT count(*) FROM (SELECT source, market_id, crop_id, variety, unit, price_date FROM mandi_prices
            GROUP BY source, market_id, crop_id, variety, unit, price_date HAVING count(*) > 1) duplicates) AS duplicate_series''',
    'targets': '''SELECT m.name, m.state, m.district,
        round(ST_Y(m.location)::numeric, 5) AS latitude,
        round(ST_X(m.location)::numeric, 5) AS longitude,
        m.location_source, count(p.id) AS observations,
        min(p.price_date) AS first_observation, max(p.price_date) AS latest_observation
      FROM mandi_markets m LEFT JOIN mandi_prices p ON p.market_id=m.id
      WHERE m.name IN ('Beri APMC','Gohana APMC','Mumbai-Onion & Potato Market')
      GROUP BY m.id ORDER BY m.name''',
    'knowledge': '''SELECT category, count(*) AS resources,
        count(*) FILTER (WHERE verified_on IS NOT NULL) AS dated_resources
      FROM knowledge_documents WHERE source_key LIKE 'scheme-%' OR source_key LIKE 'reference-%'
      GROUP BY category ORDER BY category''',
    'knowledge_total': '''SELECT count(*) AS resources,
        count(*) FILTER (WHERE category='government-scheme') AS schemes,
        count(*) FILTER (WHERE verified_on IS NOT NULL) AS dated_resources,
        count(DISTINCT source_key) AS distinct_source_keys
      FROM knowledge_documents WHERE source_key LIKE 'scheme-%' OR source_key LIKE 'reference-%' ''',
    'latest_run': '''SELECT inserted_count, updated_count, unchanged_count, rejected_count,
        latest_observation, added_commodities
      FROM mandi_import_runs WHERE source='agmarknet-ogd' ORDER BY created_at DESC LIMIT 1''',
}

async def main():
    async with get_session_maker()() as db:
        for label, sql in QUERIES.items():
            rows = (await db.execute(text(sql))).mappings().all()
            print(f'{label}={ [dict(row) for row in rows] }')
        docs = (await db.execute(text('''SELECT source_key, content_sha256 FROM knowledge_documents
            WHERE source_key LIKE 'scheme-%' OR source_key LIKE 'reference-%' ORDER BY source_key'''))).all()
        if len(docs) != 15 or len({key for key, _ in docs}) != 15:
            raise SystemExit('Acceptance failed: expected exactly 15 distinct manifest resources')
        targets = (await db.execute(text(QUERIES['targets']))).mappings().all()
        expected = {
            'Beri APMC': (28.69052, 76.57487),
            'Gohana APMC': (29.14740, 76.68469),
            'Mumbai-Onion & Potato Market': (19.07262, 73.00630),
        }
        for row in targets:
            if row['name'] not in expected or (float(row['latitude']), float(row['longitude'])) != expected[row['name']]:
                raise SystemExit(f"Acceptance failed: persisted pilot market coordinate mismatch for {row['name']}")
            if row['observations'] < 1 or not row['location_source']:
                raise SystemExit(f"Acceptance failed: market missing sourced coordinates or observations: {row['name']}")
        if {row['name'] for row in targets} != set(expected):
            raise SystemExit('Acceptance failed: one or more pilot markets are absent')
        print('PASS: 15 distinct manifest resources and all three sourced pilot locations have associated observations.')

asyncio.run(main())
'@ | & $python -
        if ($LASTEXITCODE -ne 0) { throw 'Database readback acceptance failed.' }
    } finally {
        Pop-Location
    }
} finally {
    if ($bstr -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
    if ($null -ne $secret) { $secret.Dispose() }
    $plain = $null
    $encoded = $null
    Remove-Item Env:TEST_DATABASE_URL,Env:DATABASE_URL,Env:APP_ENV,Env:KRISHINECT_ALLOW_TEST_DB_MUTATION,Env:KRISHINECT_TEST_DB_DISPOSABLE -ErrorAction SilentlyContinue
    Write-Host 'Disposable DB environment variables and mutation gates cleared.'
}
