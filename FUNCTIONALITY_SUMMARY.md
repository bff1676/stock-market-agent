# Stock Market Agent, Functionality Summary

## Overview
The current app is an end-of-day market snapshot dashboard and digest generator. It is designed to give a fast market-close read on index performance, major movers, and the day’s market narrative.

## Core functionality

### 1. End-of-day market snapshot
The app pulls a same-day market close snapshot for:
- Dow Jones
- Nasdaq Composite
- S&P 500

For each index it shows:
- current value
- point change
- percentage change
- previous close

### 2. Top movers
The app pulls market movers and shows:
- top gainers
- top losers
- symbol
- company name
- percentage move
- last price
- volume
- market cap
- stock page link

### 3. Tiny-name filtering
To avoid noisy micro-cap and penny-stock results, the mover lists support a minimum market-cap filter.

Current default:
- **$100M minimum market cap**

The UI also supports stricter presets such as:
- $500M+
- $1B+
- $5B+
- custom threshold

### 4. Market news summary
The app collects current market headlines and builds a short summary of the market’s main drivers.

Examples of themes it tries to detect:
- tech / AI sentiment
- Fed and rate pressure
- energy / geopolitical risk
- macro growth concerns
- company-specific catalysts

### 5. Streamlit dashboard UI
The app now provides a fuller browser UI with:
- major index cards
- market tone summary
- filter controls in the sidebar
- overview tab
- movers tab
- news tab
- digest preview tab
- markdown download button

### 6. Markdown digest generation
The app can generate a reusable markdown digest that includes:
- market tone
- active mover filter
- major indexes
- top gainers
- top losers
- news summary
- notable headlines

The digest can be:
- viewed in the app
- downloaded from the UI
- generated from the command line with `generate_digest.py` / `digest.cmd`

### 7. OpenClaw scheduling helper
The project includes an OpenClaw scheduling helper that can run the digest on a schedule and deliver it through OpenClaw.

Current use case:
- weekday end-of-day Telegram delivery

### 8. Local run helpers
The project includes helper scripts to:
- create a Python virtual environment
- install requirements
- launch the Streamlit app
- generate the digest from the command line
- create or update the OpenClaw cron job

## What the app currently does well
- Gives a quick market-close summary instead of delayed SEC-only signals
- Surfaces index moves, movers, and headline context in one place
- Produces a digest that works well for Telegram delivery
- Lets the user tune how investable the mover list should be

## Current limitations
- Market movers are still sourced from public web pages, so upstream layout changes can break parsing
- Even with filtering, generic market-wide mover lists can still contain speculative names
- News summaries are heuristic, not analyst-grade research
- The app does not place trades or connect to brokerages
- The app is for awareness and research, not financial advice

## Bottom line
The current stock market agent is best described as a market-close dashboard and digest tool. It gives a practical end-of-day read on the broad market, filters out much of the micro-cap noise, and produces a concise summary suitable for daily review or scheduled delivery.
