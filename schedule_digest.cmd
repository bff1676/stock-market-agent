@echo off
setlocal
cd /d "%~dp0"

where openclaw.cmd >nul 2>nul
if errorlevel 1 (
  echo [stock-market-agent] openclaw.cmd was not found on PATH.
  exit /b 1
)

set JOB_NAME=%~1
if "%JOB_NAME%"=="" set JOB_NAME=stock-agent-eod-market-snapshot

set CRON_EXPR=%~2
if "%CRON_EXPR%"=="" set CRON_EXPR=5 17 * * 1-5

set LOOKBACK_DAYS=%~3
if "%LOOKBACK_DAYS%"=="" set LOOKBACK_DAYS=1

set DELIVERY_CHANNEL=%~4
if "%DELIVERY_CHANNEL%"=="" set DELIVERY_CHANNEL=last

set DELIVERY_TO=%~5

set TZ=America/New_York
set GENERATOR=%~dp0generate_digest.py
set PYTHON_EXE=%~dp0.venv\Scripts\python.exe
set MESSAGE=In the stock-market-agent workspace, run "%PYTHON_EXE%" "%GENERATOR%" --lookback-days %LOOKBACK_DAYS% and send the resulting end-of-day market snapshot to the user. Keep the delivery concise and readable. If generation fails, explain the failure briefly.

echo [stock-market-agent] Creating OpenClaw cron job...
if "%DELIVERY_TO%"=="" (
  echo openclaw.cmd cron add --name "%JOB_NAME%" --cron "%CRON_EXPR%" --tz "%TZ%" --session isolated --announce --light-context --channel "%DELIVERY_CHANNEL%" --message "%MESSAGE%" --tools exec,read --timeout-seconds 300
  openclaw.cmd cron add --name "%JOB_NAME%" --cron "%CRON_EXPR%" --tz "%TZ%" --session isolated --announce --light-context --channel "%DELIVERY_CHANNEL%" --message "%MESSAGE%" --tools exec,read --timeout-seconds 300
) else (
  echo openclaw.cmd cron add --name "%JOB_NAME%" --cron "%CRON_EXPR%" --tz "%TZ%" --session isolated --announce --light-context --channel "%DELIVERY_CHANNEL%" --to "%DELIVERY_TO%" --message "%MESSAGE%" --tools exec,read --timeout-seconds 300
  openclaw.cmd cron add --name "%JOB_NAME%" --cron "%CRON_EXPR%" --tz "%TZ%" --session isolated --announce --light-context --channel "%DELIVERY_CHANNEL%" --to "%DELIVERY_TO%" --message "%MESSAGE%" --tools exec,read --timeout-seconds 300
)
