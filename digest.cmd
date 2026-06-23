@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [stock-market-agent] Virtual environment not found.
  echo Run run.cmd once first, then try again.
  exit /b 1
)

.venv\Scripts\python generate_digest.py %*

