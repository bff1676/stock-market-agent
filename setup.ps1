$ErrorActionPreference = 'Stop'

python -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -r requirements.txt

Write-Host "Setup complete. Run .\\run.ps1 to start the dashboard." -ForegroundColor Green
