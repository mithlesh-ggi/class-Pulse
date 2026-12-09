Write-Host "=== ClassPulse Beginner Windows Setup ===" -ForegroundColor Cyan

python --version
if ($LASTEXITCODE -ne 0) { Write-Error "Python 3.11+ is required."; exit 1 }

node --version
if ($LASTEXITCODE -ne 0) { Write-Error "Node.js 20 LTS+ is required."; exit 1 }

if (-Not (Test-Path ".venv")) {
    python -m venv .venv
}
& .\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r backend/requirements.txt
pip install -r ai/requirements.txt

if (-Not (Test-Path "backend\.env")) { Copy-Item "backend\.env.example" "backend\.env" }
if (-Not (Test-Path "frontend\.env")) { Copy-Item "frontend\.env.example" "frontend\.env" }

New-Item -ItemType Directory -Force -Path "storage/evidence","storage/recordings","storage/logs" | Out-Null
python scripts/create_admin.py

Push-Location frontend
npm install
Pop-Location

Write-Host "Setup complete! Use scripts\start_backend.bat and scripts\start_frontend.bat to run." -ForegroundColor Green
