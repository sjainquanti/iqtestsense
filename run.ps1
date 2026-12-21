# Local single-process runner (no Docker required)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$env:Path = "$env:USERPROFILE\.local\bin;$env:USERPROFILE\.local\node;$env:Path"
$env:PYTHONPATH = $Root
$env:DATA_DIR = Join-Path $Root "data"
$env:STATIC_DIR = Join-Path $Root "frontend\dist"

if (-not (Test-Path ".\.venv\Scripts\uvicorn.exe")) {
  uv venv .venv
  uv pip install -r backend/requirements.txt
}

if (-not (Test-Path ".\frontend\dist\index.html")) {
  Push-Location frontend
  npm install
  npm run build
  Pop-Location
}

Write-Host "Starting Test Reporting Agent on http://127.0.0.1:8080"
& .\.venv\Scripts\uvicorn.exe backend.app.main:app --host 127.0.0.1 --port 8080
