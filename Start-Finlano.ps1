$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
function Check-Exit($Message) { if ($LASTEXITCODE -ne 0) { throw $Message } }
if (!(Test-Path "requirements.txt") -or !(Test-Path "backend\bootstrap.py") -or !(Test-Path "frontend\dist\index.html")) { throw "Extract the complete Finlano ZIP before running this script." }
if (!(Test-Path ".venv\Scripts\python.exe")) {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        py -3.12 -m venv .venv
        if ($LASTEXITCODE -ne 0) { python -m venv .venv }
    } else { python -m venv .venv }
    Check-Exit "Python virtual environment creation failed. Install Python 3.12."
}
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
Check-Exit "Python dependency installation failed."
& $python -m backend.bootstrap
Check-Exit "Reviewer account setup failed."
Write-Host "Finlano is available at http://127.0.0.1:8000 once startup completes."
Write-Host "Local review only. Keep this terminal open; Ctrl+C stops the application."
& $python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
