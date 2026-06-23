# Stock Market Agent

This project now focuses on a practical **end-of-day market snapshot** instead of delayed SEC filing alerts.

## What it does now

- Pulls same-day market moves for:
  - **Dow Jones**
  - **Nasdaq Composite**
  - **S&P 500**
- Lists the **top 5 gainers** and **top 5 losers**
- Filters out tiny names by default using a **minimum $100M market cap** for mover lists
- Builds a short **market-news summary** from current headlines
- Generates a copyable markdown digest for OpenClaw delivery
- Includes a Streamlit dashboard for quick review

## Why this replaced the SEC-filing workflow

The earlier SEC-focused version was useful for idea research, but it was fundamentally delayed. For a daily agent that should feel timely, end-of-day price action and market context are more useful.

## Data sources used

- **Google Finance** for major-index snapshot data and market-related headlines
- **StockAnalysis** for top gainers and top losers

These are public web sources, so formatting changes upstream can require parser updates.

## Run the app

### Windows PowerShell

```powershell
.\setup.ps1
.\run.ps1
```

### Manual

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Generate the digest from the command line

```cmd
cd C:\Users\benfi\.openclaw\workspace\stock-market-agent
digest.cmd
```

Optional output file:

```cmd
digest.cmd --output output\latest_digest.md
```

Optional detail controls:

```cmd
digest.cmd --movers-count 5 --news-count 5 --min-market-cap 100000000
```

## Create an OpenClaw cron job for delivery

This project includes `schedule_digest.cmd` for OpenClaw cron setup.

Default behavior:

- job name: `stock-agent-eod-market-snapshot`
- schedule: weekdays at **5:05 PM America/New_York**
- delivery channel: `last`

Run it like this:

```cmd
cd C:\Users\benfi\.openclaw\workspace\stock-market-agent
schedule_digest.cmd
```

Example with custom settings:

```cmd
schedule_digest.cmd stock-agent-eod-market-snapshot "5 17 * * 1-5"
```

## Notes

- This project is for market awareness and research, not financial advice.
- The app is designed to be useful even if you never open the dashboard, because the markdown digest is the main output.
