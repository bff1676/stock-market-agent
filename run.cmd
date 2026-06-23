@echo off
setlocal
cd /d "%~dp0"

echo [stock-market-agent] Starting...

where python >nul 2>nul
if errorlevel 1 (
  echo [stock-market-agent] Python was not found on PATH.
  echo Install Python or add it to PATH, then run this script again.
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo [stock-market-agent] Creating virtual environment...
  python -m venv .venv
  if errorlevel 1 exit /b 1

  echo [stock-market-agent] Upgrading pip...
  .venv\Scripts\python -m pip install --upgrade pip
  if errorlevel 1 exit /b 1

  echo [stock-market-agent] Installing requirements...
  .venv\Scripts\python -m pip install -r requirements.txt
  if errorlevel 1 exit /b 1
)

if not exist "config\investors.yaml" if exist "config\investors.example.yaml" (
  echo [stock-market-agent] Creating config\investors.yaml from example...
  copy /Y "config\investors.example.yaml" "config\investors.yaml" >nul
)

echo [stock-market-agent] Launching Streamlit...
.venv\Scripts\python -m streamlit run app.py
