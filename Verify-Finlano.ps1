$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
if (!(Test-Path ".venv\Scripts\python.exe")) { throw "Run Start-Finlano.ps1 once to install the application, then stop it." }
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$qa = Join-Path ([System.IO.Path]::GetTempPath()) ("finlano-qa-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $qa | Out-Null
$env:FINLANO_TEST_ISOLATION = "true"
$env:NEXAPAY_STATE = Join-Path $qa "state.db"
$env:DATABASE_URL = ""
$env:SYNTHETIC_DEMO = "true"
$env:SECURE_COOKIE = "false"
$env:LLM_MODE = "disabled"
$env:JWT_SECRET = [guid]::NewGuid().ToString()+[guid]::NewGuid().ToString()
$env:DEMO_PASSWORD = [guid]::NewGuid().ToString()
$env:NEXA_TEST_URL = "http://127.0.0.1:8789"
$env:DESIGN_QA_DIR = Join-Path $qa "screenshots"
# Tests use a separate disposable state, not the application's reviewer data.
& $python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw "Backend regression failed." }
& $python -m pip install playwright
if ($LASTEXITCODE -ne 0) { throw "Playwright installation failed." }
& $python -m playwright install chromium
if ($LASTEXITCODE -ne 0) { throw "Chromium installation failed." }
& $python -m backend.bootstrap | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Test setup failed." }
$probe = New-Object System.Net.Sockets.TcpClient
try { $probe.Connect("127.0.0.1",8789); throw "Port 8789 already in use; choose a different test host." } catch [System.Net.Sockets.SocketException] {} finally { $probe.Dispose() }
$server = Start-Process -FilePath $python -ArgumentList "-m uvicorn backend.main:app --host 127.0.0.1 --port 8789" -PassThru -RedirectStandardOutput (Join-Path $qa "server.log") -RedirectStandardError (Join-Path $qa "server-error.log")
try {
    $ready = $false
    for ($i = 0; $i -lt 40; $i++) {
        try { $result = Invoke-RestMethod "$env:NEXA_TEST_URL/api/health"; if ($result.status -eq "ok") { $ready = $true; break } } catch {}
        Start-Sleep -Milliseconds 500
    }
    if (!$ready -or $server.HasExited) { throw "Disposable QA server did not start." }
    & $python tests/browser_operations.py
    if ($LASTEXITCODE -ne 0) { throw "Operations browser regression failed." }
    & $python tests/browser_engagement.py
    if ($LASTEXITCODE -ne 0) { throw "Browser workflow regression failed." }
    & $python tests/browser_design.py
    if ($LASTEXITCODE -ne 0) { throw "Browser design regression failed." }
    & $python tests/browser_recovery.py
    if ($LASTEXITCODE -ne 0) { throw "Browser recovery regression failed." }
    Write-Host "QA passed. Test output: $qa"
} finally {
    if (!$server.HasExited) { Stop-Process -Id $server.Id -Force }
}
