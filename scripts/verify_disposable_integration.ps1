# Owner-side verification only. Run from a fresh PowerShell; do not share credentials.
param([switch]$AuthenticationOnly, [switch]$MandiSyncOnly, [switch]$MandiLiveSync)
$ErrorActionPreference = 'Stop'
if ($AuthenticationOnly -and ($MandiSyncOnly -or $MandiLiveSync)) { throw 'Select only one targeted suite.' }
[string[]]$testPaths = if ($MandiSyncOnly) { @('tests/test_mandi_import.py','tests/test_governance.py::test_admin_routes_are_guarded_and_audited') } elseif ($AuthenticationOnly) { @('tests/test_auth.py','tests/test_auth_lifecycle.py','tests/test_google_auth_lifecycle.py') } else { @('tests') }
$expected = if ($MandiSyncOnly) { 6 } elseif ($AuthenticationOnly) { 28 } else { 104 }
$passes = if ($MandiLiveSync -and -not $MandiSyncOnly) { 0 } elseif ($AuthenticationOnly -or $MandiSyncOnly) { 1 } else { 2 }
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Repository virtual environment is missing.' }
if ($env:PYTEST_ADDOPTS -or ($env:PYTHONOPTIMIZE -and $env:PYTHONOPTIMIZE -ne '0')) {
    throw 'Use a fresh shell without PYTEST_ADDOPTS or Python assertion optimization.'
}

function Clear-MutationGate {
    Remove-Item Env:KRISHINECT_ALLOW_TEST_DB_MUTATION,Env:KRISHINECT_TEST_DB_DISPOSABLE -ErrorAction SilentlyContinue
}

function Assert-DisposableIdentity {
    # No mutations or migrations are allowed until the parsed AND actual targets match.
    @'
import os
import psycopg2
from sqlalchemy.engine import make_url

try:
    url = make_url(os.environ['TEST_DATABASE_URL'])
    if (url.drivername, url.host, url.port, url.database, url.username) != (
        'postgresql+asyncpg', '127.0.0.1', 55433, 'krishinect_test_disposable', 'krishinect_test'
    ) or url.query or not url.password:
        raise RuntimeError('Unexpected parsed target')
    connection = psycopg2.connect(
        host=url.host, port=url.port, dbname=url.database, user=url.username,
        password=url.password, connect_timeout=5, options='-c default_transaction_read_only=on'
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute('''SELECT current_database(), current_user, host(inet_server_addr()),
                inet_server_port(), current_setting('server_version'), postgis_lib_version(),
                current_setting('transaction_read_only')''')
            db, role, host, port, pg, gis, read_only = cursor.fetchone()
            if (db, role, host, port, pg.split()[0], gis, read_only) != (
                'krishinect_test_disposable', 'krishinect_test', '127.0.0.1', 55433, '18.4', '3.6.2', 'on'
            ):
                raise RuntimeError('Unexpected actual target')
            cursor.execute('SELECT version_num FROM alembic_version')
            if cursor.fetchall() != [('014_google_oidc',)]:
                raise RuntimeError('Run the separately authorized disposable 014 migration first')
            print('Verified isolated target:', host, port, db, role, 'PostgreSQL', pg, 'PostGIS', gis)
    finally:
        connection.close()
except Exception as error:
    raise SystemExit('Disposable identity verification failed: ' + type(error).__name__) from None
'@ | & $python -
    if ($LASTEXITCODE -ne 0) { throw 'Identity verification failed; do not run integration tests.' }
}

Clear-MutationGate
Remove-Item Env:TEST_DATABASE_URL,Env:DATABASE_URL,Env:GOOGLE_OAUTH_ENABLED,Env:GOOGLE_OAUTH_CLIENT_ID,Env:GOOGLE_OAUTH_CLIENT_SECRET,Env:GOOGLE_OAUTH_REDIRECT_URI -ErrorAction SilentlyContinue
$secret = $null
$bstr = [IntPtr]::Zero
$pushed = $false
try {
    $secret = Read-Host 'Password for disposable krishinect_test on port 55433' -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
    $plain = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    if ([string]::IsNullOrEmpty($plain)) { throw 'A dedicated test-role password is required.' }
    $encoded = [Uri]::EscapeDataString($plain)
    $env:TEST_DATABASE_URL = "postgresql+asyncpg://krishinect_test:$encoded@127.0.0.1:55433/krishinect_test_disposable"
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    $bstr = [IntPtr]::Zero
    $plain = $null
    $encoded = $null
    $secret.Dispose()
    $secret = $null

    $env:APP_ENV = 'test'
    $env:EMAIL_PROVIDER = 'memory'
    $env:GOOGLE_OAUTH_ENABLED = 'false'
    $env:AUTH_COOKIE_SECURE = 'false'
    $env:JWT_SECRET_KEY = [Guid]::NewGuid().ToString('N') + [Guid]::NewGuid().ToString('N')
    # The repository fixture will replace the sentinel only after its safety gate passes.
    $env:DATABASE_URL = 'postgresql+asyncpg://blocked:blocked@127.0.0.1:1/blocked'

    Push-Location (Join-Path $repo 'backend')
    $pushed = $true
    & $python -c "import asyncio; loop=asyncio.new_event_loop(); loop.close()"
    if ($LASTEXITCODE -ne 0) { throw 'Windows asyncio preflight failed.' }
    $env:KRISHINECT_ENABLE_WINDOWS_ASYNC_TESTS = '1'

    for ($pass = 1; $pass -le $passes; $pass++) {
        Clear-MutationGate
        Assert-DisposableIdentity
        $env:KRISHINECT_ALLOW_TEST_DB_MUTATION = '1'
        $env:KRISHINECT_TEST_DB_DISPOSABLE = 'YES'
        & $python -c "import os; from app.core.database_safety import is_safe_test_database_configuration as safe; assert safe(test_database_url=os.environ['TEST_DATABASE_URL'], app_environment=os.environ['APP_ENV'], mutation_opt_in=os.environ['KRISHINECT_ALLOW_TEST_DB_MUTATION'], disposable_acknowledgement=os.environ['KRISHINECT_TEST_DB_DISPOSABLE']); print('Repository mutation gate passed')"
        if ($LASTEXITCODE -ne 0) { throw 'Repository mutation gate failed.' }
        Write-Host "Warning-strict integration run $pass of $passes (expected collection: $expected)"
        # A zero pytest exit code alone is insufficient (a skipped suite can exit 0).
        # Use a fresh temporary report and never print its raw content.
        $report = New-TemporaryFile
        try {
            & $python -m pytest @testPaths -q -W error --tb=short -rs "--junitxml=$($report.FullName)"
            if ($LASTEXITCODE -ne 0) { throw "Integration run $pass failed; triage actual failures before another run." }
            [xml]$results = Get-Content -LiteralPath $report.FullName -Raw
            $suites = @($results.testsuites.testsuite)
            $total = $failed = $skipped = $errors = 0
            foreach ($suite in $suites) {
                $total += [int]$suite.tests
                $failed += [int]$suite.failures
                $skipped += [int]$suite.skipped
                $errors += [int]$suite.errors
            }
            if ($total -ne $expected -or $failed -ne 0 -or $skipped -ne 0 -or $errors -ne 0) {
                throw "Run $pass did not satisfy the $expected-case, zero-failure, zero-skip gate."
            }
            Write-Host "Run $pass verified: $expected passed; 0 failed, skipped or errors."
        } finally {
            Remove-Item -LiteralPath $report.FullName -ErrorAction SilentlyContinue
        }
    }
    if ($passes -gt 0) { Write-Host "All $passes warning-strict $expected-case integration runs passed." }
    else { Write-Host 'Live-only mode: owner has already verified the six targeted database cases; not repeating tests.' }
    if ($MandiLiveSync) {
        Clear-MutationGate
        Assert-DisposableIdentity
        if ((Read-Host 'Confirm no known provider restriction, prior cooldown elapsed, and authorize ONE bounded live disposable sync; type MANDI-DISPOSABLE-SYNC') -ne 'MANDI-DISPOSABLE-SYNC') { throw 'Live sync not approved.' }
        $env:KRISHINECT_ALLOW_TEST_DB_MUTATION = '1'
        $env:KRISHINECT_TEST_DB_DISPOSABLE = 'YES'
        $env:DATABASE_URL = $env:TEST_DATABASE_URL
        $env:MANDI_SYNC_ENABLED = 'true'
        $env:MANDI_SYNC_TRANSPORT = 'curl'
        try {
            $result = & $python -B -m app.services.mandi_daily_sync --scheduled
            if ($LASTEXITCODE -ne 0) { throw 'Live sync failed; preserve existing data and stop.' }
            try { $status = ($result -join "`n") | ConvertFrom-Json } catch { throw 'Sync did not complete; inspect status and do not repeat.' }
            if ($status.status -ne 'succeeded') { throw 'Live sync did not record success.' }
            $status | ConvertTo-Json -Depth 4
        } finally {
            Remove-Item Env:MANDI_SYNC_ENABLED,Env:MANDI_SYNC_TRANSPORT -ErrorAction SilentlyContinue
        }
    }
} finally {
    if ($bstr -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
    if ($null -ne $secret) { $secret.Dispose() }
    $plain = $null
    $encoded = $null
    Clear-MutationGate
    Remove-Item Env:TEST_DATABASE_URL,Env:DATABASE_URL,Env:JWT_SECRET_KEY,Env:APP_ENV,Env:EMAIL_PROVIDER,Env:AUTH_COOKIE_SECURE,Env:GOOGLE_OAUTH_ENABLED,Env:GOOGLE_OAUTH_CLIENT_ID,Env:GOOGLE_OAUTH_CLIENT_SECRET,Env:GOOGLE_OAUTH_REDIRECT_URI,Env:KRISHINECT_ENABLE_WINDOWS_ASYNC_TESTS -ErrorAction SilentlyContinue
    if ($pushed) { Pop-Location }
    Write-Host 'Process-local test credentials and mutation flags cleared.'
}
