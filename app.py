from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st
import yaml

from stock_agent.sec import SecClient, TRACKED_FORMS
from stock_agent.signals import score_filing

ROOT = Path(__file__).parent
CONFIG_PATH = ROOT / "config" / "investors.yaml"
EXAMPLE_CONFIG_PATH = ROOT / "config" / "investors.example.yaml"

st.set_page_config(page_title="Investor Filing Radar", layout="wide")
st.title("Investor Filing Radar")
st.caption("Public SEC filing monitor for tracking notable investors and surfacing research leads.")


@st.cache_data(ttl=3600)
def load_config() -> dict:
    path = CONFIG_PATH if CONFIG_PATH.exists() else EXAMPLE_CONFIG_PATH
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


@st.cache_data(ttl=900)
def load_recent_filings(cik: str, limit: int) -> pd.DataFrame:
    client = SecClient()
    return client.recent_filings(cik=cik, forms=TRACKED_FORMS, limit=limit)


config = load_config()
investors = config.get("investors", [])

with st.sidebar:
    st.header("Settings")
    limit = st.slider("Filings per investor", min_value=5, max_value=50, value=15, step=5)
    st.markdown("Tracked forms:")
    st.code(", ".join(TRACKED_FORMS))

    if not CONFIG_PATH.exists():
        st.info("Using example config. Copy config/investors.example.yaml to config/investors.yaml and customize it.")

if not investors:
    st.warning("No investors configured yet.")
    st.stop()

all_rows: list[dict] = []
errors: list[str] = []

for investor in investors:
    name = investor.get("name", "Unknown Investor")
    cik = str(investor.get("cik", "")).strip()

    if not cik or cik == "0000000000":
        errors.append(f"{name}: missing a real SEC CIK in config/investors.yaml")
        continue

    try:
        filings = load_recent_filings(cik, limit)
    except Exception as exc:
        errors.append(f"{name}: {exc}")
        continue

    if filings.empty:
        continue

    for row in filings.to_dict(orient="records"):
        score, priority = score_filing(row["form"], row["filing_date"])
        all_rows.append(
            {
                "investor": name,
                "form": row["form"],
                "filing_date": row["filing_date"],
                "report_date": row.get("report_date") or "",
                "priority": priority,
                "score": score,
                "document": row.get("primary_doc_description") or row.get("primary_document") or "",
                "sec_url": row["sec_url"],
            }
        )

if errors:
    with st.expander("Config / fetch issues", expanded=False):
        for err in errors:
            st.write(f"- {err}")

if not all_rows:
    st.warning("No tracked filings were returned for the current config.")
    st.stop()

frame = pd.DataFrame(all_rows).sort_values(["score", "filing_date"], ascending=[False, False])

col1, col2, col3 = st.columns(3)
col1.metric("Tracked investors", len({row['investor'] for row in all_rows}))
col2.metric("Filings surfaced", len(frame))
col3.metric("High-priority filings", int((frame["priority"] == "High").sum()))

st.subheader("Recent filings")
st.dataframe(
    frame,
    use_container_width=True,
    column_config={
        "sec_url": st.column_config.LinkColumn("SEC filing"),
        "score": st.column_config.NumberColumn("Score", help="Simple recency + form-type priority score"),
    },
)

st.subheader("What this MVP does well")
st.markdown(
    """
- Tracks public SEC filings for a hand-picked investor list
- Surfaces the filings that likely deserve attention first
- Keeps the workflow explainable with direct links to source documents

**Best next upgrade:** parse 13F holdings tables so the app can detect new positions, exits, and meaningful size changes.
"""
)
