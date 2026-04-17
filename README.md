# Stock Market Agent MVP

This project starts with a practical first application: an **Investor Filing Radar**.

Instead of trying to blindly copy famous investors, the agent should help you do better research by answering:

- Which investors filed something interesting recently?
- Was it a broad quarterly portfolio update, an activist stake, or insider activity?
- Which filings deserve follow-up research?
- What secondary applications should we generate next to make the workflow better?

## Why this is the right first app

A good stock agent should be:

- **Public-data first**: SEC data is auditable and free.
- **Explainable**: every alert should point back to a filing.
- **Research-oriented**: useful for idea generation, not blind copy-trading.
- **Composable**: each capability can become its own small app.

## MVP included here

- A Streamlit dashboard
- A small SEC submissions client
- YAML config for investors you want to monitor
- Basic filing-priority logic
- Links back to the original SEC filing pages

## What to monitor first

For a solid v1, focus on these public filing types:

- **13F-HR / 13F-HR/A**: quarterly institutional holdings snapshots
- **SC 13D / SC 13G**: activist or major beneficial ownership filings
- **Form 4**: insider buys/sells

## Important limitations

- 13F data is delayed and incomplete, it is not real-time.
- Famous-investor tracking is best used for **idea discovery**, not automatic investing.
- This project is a research assistant, not financial advice.

## Applications worth generating next

After this radar is running, the most valuable follow-up apps are:

1. **13F Change Parser**
   - Parse holdings tables from 13F filings
   - Detect new positions, exits, and size changes

2. **Conviction Tracker**
   - Score repeat buying, concentrated positions, and holding persistence
   - Rank ideas by consistency across filings

3. **Idea Workbench**
   - For any ticker, generate a research packet:
     - recent filings
     - thesis notes
     - risks
     - valuation checklist
     - links to primary sources

4. **Weekly Digest Agent**
   - Summarize the week’s notable filings
   - Highlight what deserves deeper reading

## Suggested architecture

### Data layer

- SEC submissions API
- SEC filing documents / attachment pages
- Optional later: price data provider, earnings calendar, transcripts

### Agent layer

- Filing ingestion
- Normalization
- Priority / signal scoring
- Summarization
- App generation for focused workflows

### UI layer

- Filing radar dashboard
- Ticker thesis pages
- Weekly digest output
- Optional alerts via OpenClaw cron later

## Running the MVP

### Windows PowerShell

```powershell
.\setup.ps1
.\run.ps1
```

### Manual

```bash
pip install -r requirements.txt
copy config\investors.example.yaml config\investors.yaml
streamlit run app.py
```

Then edit `config/investors.yaml` and add the investors you want to track.

## Recommended next build order

1. Get the filing radar working with your investor list
2. Add parsing for 13F holdings tables
3. Add summaries and ranking
4. Add scheduled digests / alerts
5. Add ticker-level research packets

If you want, the next step after this scaffold is for me to build either:

- the **13F holdings parser**, or
- a **daily digest/alert workflow** for OpenClaw
