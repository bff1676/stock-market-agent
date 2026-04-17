from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st
import yaml

from stock_agent.sec import FUND_FORMS, INVESTOR_FORMS, SecClient
from stock_agent.signals import score_filing

ROOT = Path(__file__).parent
CONFIG_PATH = ROOT / "config" / "investors.yaml"
EXAMPLE_CONFIG_PATH = ROOT / "config" / "investors.example.yaml"

st.set_page_config(page_title="Investor + Fund Radar", layout="wide")
st.title("Investor + Fund Radar")
st.caption("Public SEC filing monitor with separate views for investor managers and mutual funds/share classes.")


@st.cache_data(ttl=3600)
def load_config() -> dict:
    path = CONFIG_PATH if CONFIG_PATH.exists() else EXAMPLE_CONFIG_PATH
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


@st.cache_data(ttl=900)
def load_recent_filings(cik: str, forms: tuple[str, ...], limit: int) -> pd.DataFrame:
    client = SecClient()
    return client.recent_filings(cik=cik, forms=forms, limit=limit)


config = load_config()
watchlist = config.get("investors", [])

with st.sidebar:
    st.header("Settings")
    limit = st.slider("Filings per entry", min_value=5, max_value=50, value=15, step=5)
    if not CONFIG_PATH.exists():
        st.info("Using example config. Copy config/investors.example.yaml to config/investors.yaml and customize it.")

if not watchlist:
    st.warning("No watchlist entries configured yet.")
    st.stop()

watchlist_df = pd.DataFrame(watchlist).fillna("")

all_rows: list[dict] = []
issues: list[dict] = []

for entry in watchlist:
    name = entry.get("name", "Unknown")
    kind = entry.get("kind", "investor_entity")
    status = entry.get("status", "active")
    cik = str(entry.get("cik", "")).strip()
    forms = tuple(INVESTOR_FORMS if kind == "investor_entity" else FUND_FORMS)

    if not cik or cik == "0000000000":
        issues.append(
            {
                "name": name,
                "kind": kind,
                "status": status,
                "issue": "Missing confirmed SEC CIK",
                "notes": entry.get("notes", ""),
            }
        )
        continue

    try:
        filings = load_recent_filings(cik, forms, limit)
    except Exception as exc:
        issues.append(
            {
                "name": name,
                "kind": kind,
                "status": status,
                "issue": str(exc),
                "notes": entry.get("notes", ""),
            }
        )
        continue

    if filings.empty:
        continue

    label = entry.get("person") or entry.get("symbol") or ""

    for row in filings.to_dict(orient="records"):
        score, priority = score_filing(row["form"], row["filing_date"])
        all_rows.append(
            {
                "kind": kind,
                "label": label,
                "name": name,
                "status": status,
                "form": row["form"],
                "filing_date": row["filing_date"],
                "report_date": row.get("report_date") or "",
                "priority": priority,
                "score": score,
                "document": row.get("primary_doc_description") or row.get("primary_document") or "",
                "sec_url": row["sec_url"],
            }
        )

rows_df = pd.DataFrame(all_rows) if all_rows else pd.DataFrame()
issues_df = pd.DataFrame(issues) if issues else pd.DataFrame()

summary1, summary2, summary3 = st.columns(3)
summary1.metric("Watchlist entries", len(watchlist_df))
summary2.metric("Investor managers", int((watchlist_df.get("kind", "") == "investor_entity").sum()))
summary3.metric("Funds / share classes", int((watchlist_df.get("kind", "") == "fund_share_class").sum()))

st.subheader("Watchlist")
st.dataframe(
    watchlist_df[[col for col in ["name", "person", "symbol", "kind", "status", "cik", "notes"] if col in watchlist_df.columns]],
    use_container_width=True,
)

manager_tab, fund_tab, issues_tab = st.tabs(["Investor managers", "Funds / share classes", "Config issues"])

with manager_tab:
    st.markdown("Focus: 13F, 13D/13G, and Form 4 style monitoring.")
    manager_rows = rows_df[rows_df["kind"] == "investor_entity"] if not rows_df.empty else pd.DataFrame()
    if manager_rows.empty:
        st.info("No investor-manager filings loaded yet.")
    else:
        st.dataframe(
            manager_rows.sort_values(["score", "filing_date"], ascending=[False, False]),
            use_container_width=True,
            column_config={
                "sec_url": st.column_config.LinkColumn("SEC filing"),
                "score": st.column_config.NumberColumn("Score"),
            },
        )

with fund_tab:
    st.markdown("Focus: mutual fund and share-class level filings such as 497K, N-CSR, N-PX, and related forms.")
    fund_rows = rows_df[rows_df["kind"] == "fund_share_class"] if not rows_df.empty else pd.DataFrame()
    if fund_rows.empty:
        st.info("No fund/share-class filings loaded yet.")
    else:
        st.dataframe(
            fund_rows.sort_values(["score", "filing_date"], ascending=[False, False]),
            use_container_width=True,
            column_config={
                "sec_url": st.column_config.LinkColumn("SEC filing"),
                "score": st.column_config.NumberColumn("Score"),
            },
        )

with issues_tab:
    st.markdown("Entries that still need cleanup, confirmation, or better entity mapping.")
    if issues_df.empty:
        st.success("No config issues detected.")
    else:
        st.dataframe(issues_df, use_container_width=True)

st.subheader("Next high-value upgrade")
st.markdown(
    """
**Best next build:** add a 13F holdings parser so investor-manager entries can detect:

- new positions
- complete exits
- meaningful size changes
- repeated buying themes across quarters
"""
)
