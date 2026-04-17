$ErrorActionPreference = 'Stop'

if (-not (Test-Path .\.venv\Scripts\python.exe)) {
    Write-Host "Virtual environment not found. Run .\\setup.ps1 first." -ForegroundColor Yellow
    exit 1
}

.\.venv\Scripts\python -m streamlit run app.py
