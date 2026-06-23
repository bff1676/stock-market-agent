from __future__ import annotations

import pandas as pd
import streamlit as st

from stock_agent.digest import build_digest
from stock_agent.market_data import DEFAULT_MIN_MARKET_CAP, fetch_market_snapshot

st.set_page_config(page_title="End-of-Day Market Snapshot", layout="wide")

st.markdown(
    """
    <style>
      .block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
      .metric-card {
        border: 1px solid rgba(120, 120, 120, 0.2);
        border-radius: 14px;
        padding: 0.9rem 1rem;
        background: rgba(255,255,255,0.02);
      }
      .section-card {
        border: 1px solid rgba(120, 120, 120, 0.18);
        border-radius: 16px;
        padding: 1rem 1.1rem;
        background: rgba(255,255,255,0.02);
      }
      .tiny-muted {opacity: 0.75; font-size: 0.9rem;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=900)
def load_snapshot(movers_count: int, news_count: int, min_market_cap: float) -> dict:
    return fetch_market_snapshot(movers_count=movers_count, news_limit=news_count, min_market_cap=min_market_cap)


def fmt_money(value: float | int | None) -> str:
    if value is None:
        return "n/a"
    number = float(value)
    abs_number = abs(number)
    for threshold, suffix in ((1_000_000_000_000, "T"), (1_000_000_000, "B"), (1_000_000, "M"), (1_000, "K")):
        if abs_number >= threshold:
            return f"${number / threshold:,.2f}{suffix}"
    return f"${number:,.0f}"


def fmt_volume(value: float | int | None) -> str:
    if value is None:
        return "n/a"
    number = float(value)
    abs_number = abs(number)
    for threshold, suffix in ((1_000_000_000, "B"), (1_000_000, "M"), (1_000, "K")):
        if abs_number >= threshold:
            return f"{number / threshold:,.2f}{suffix}"
    return f"{number:,.0f}"


def mover_view(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    view = df[["symbol", "name", "change_pct", "price", "volume", "market_cap", "url"]].copy()
    view["change_pct"] = view["change_pct"].map(lambda x: f"{float(x):+,.2f}%")
    view["price"] = view["price"].map(lambda x: f"${float(x):,.2f}" if float(x) >= 10 else (f"${float(x):,.3f}" if float(x) >= 1 else f"${float(x):,.4f}"))
    view["volume"] = view["volume"].map(fmt_volume)
    view["market_cap"] = view["market_cap"].map(fmt_money)
    view.columns = ["Symbol", "Name", "% Change", "Price", "Volume", "Market Cap", "Link"]
    return view


with st.sidebar:
    st.header("Controls")
    movers_count = st.slider("Top gainers / losers", min_value=3, max_value=10, value=5, step=1)
    news_count = st.slider("News headlines", min_value=3, max_value=10, value=5, step=1)

    preset = st.selectbox(
        "Mover filter preset",
        options=["$100M+", "$500M+", "$1B+", "$5B+", "Custom"],
        index=0,
    )
    preset_values = {
        "$100M+": 100_000_000,
        "$500M+": 500_000_000,
        "$1B+": 1_000_000_000,
        "$5B+": 5_000_000_000,
    }
    if preset == "Custom":
        min_market_cap_billions = st.slider(
            "Minimum mover market cap ($B)",
            min_value=0.1,
            max_value=50.0,
            value=max(DEFAULT_MIN_MARKET_CAP / 1_000_000_000, 0.1),
            step=0.1,
        )
        min_market_cap = min_market_cap_billions * 1_000_000_000
    else:
        min_market_cap = preset_values[preset]
        min_market_cap_billions = min_market_cap / 1_000_000_000
        st.caption(f"Using preset filter: market cap >= {fmt_money(min_market_cap)}")

    if st.button("Refresh snapshot", use_container_width=True):
        st.cache_data.clear()

    st.caption("This app now focuses on same-day market snapshots instead of delayed SEC filing alerts.")

try:
    snapshot = load_snapshot(movers_count=movers_count, news_count=news_count, min_market_cap=min_market_cap)
except Exception as exc:
    st.error(f"Could not load the market snapshot: {exc}")
    st.stop()

payload = build_digest(snapshot)
indices_df = payload["indices"]
gainers_df = payload["gainers"]
losers_df = payload["losers"]
news_df = payload["news"]

avg_index_move = float(indices_df["pct_change"].mean()) if not indices_df.empty else 0.0
positive_indexes = int((indices_df["pct_change"] > 0).sum()) if not indices_df.empty else 0
negative_indexes = int((indices_df["pct_change"] < 0).sum()) if not indices_df.empty else 0

st.title("Market Close Dashboard")
st.subheader(snapshot.get("tone", "End-of-day market snapshot"))
st.caption(
    f"Generated: {snapshot['generated_at'].strftime('%Y-%m-%d %I:%M %p ET')} | "
    f"Mover filter: market cap >= {fmt_money(min_market_cap)}"
)

if not indices_df.empty:
    cards = st.columns(len(indices_df))
    for card, (_, row) in zip(cards, indices_df.iterrows()):
        with card:
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.metric(
                row["display_name"],
                f"{float(row['value']):,.2f}",
                f"{float(row['change']):+,.2f} ({float(row['pct_change']):+,.2f}%)",
            )
            st.markdown("</div>", unsafe_allow_html=True)

summary_row = st.columns(4)
summary_row[0].metric("Average index move", f"{avg_index_move:+.2f}%")
summary_row[1].metric("Indexes up", positive_indexes)
summary_row[2].metric("Indexes down", negative_indexes)
summary_row[3].metric("Mover coverage", f"{len(gainers_df)} gainers, {len(losers_df)} losers")

overview_tab, movers_tab, news_tab, digest_tab = st.tabs(["Overview", "Movers", "News", "Digest"])

with overview_tab:
    left, right = st.columns([1.15, 0.85])

    with left:
        st.markdown("### Major index recap")
        if not indices_df.empty:
            details_df = indices_df[["display_name", "value", "change", "pct_change", "previous_close"]].copy()
            details_df.columns = ["Index", "Value", "Change", "% Change", "Previous Close"]
            st.dataframe(details_df, use_container_width=True, hide_index=True)

    with right:
        st.markdown("### Market read")
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        for bullet in payload.get("news_summary", []):
            st.markdown(f"- {bullet}")
        st.markdown("</div>", unsafe_allow_html=True)

with movers_tab:
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Top gainers")
        if gainers_df.empty:
            st.info(f"No gainers matched the current filter of {fmt_money(min_market_cap)} or higher.")
        else:
            st.dataframe(
                mover_view(gainers_df),
                use_container_width=True,
                hide_index=True,
                column_config={"Link": st.column_config.LinkColumn("Stock page")},
            )

    with col2:
        st.markdown("### Top losers")
        if losers_df.empty:
            st.info(f"No losers matched the current filter of {fmt_money(min_market_cap)} or higher.")
        else:
            st.dataframe(
                mover_view(losers_df),
                use_container_width=True,
                hide_index=True,
                column_config={"Link": st.column_config.LinkColumn("Stock page")},
            )

with news_tab:
    st.markdown("### Notable headlines")
    if news_df.empty:
        st.info("No market headlines available.")
    else:
        for article in news_df.to_dict(orient="records"):
            source = article.get("source") or "Source"
            published = article.get("published_at") or ""
            title = article.get("title") or "Untitled"
            url = article.get("url") or ""
            summary = article.get("summary") or ""
            with st.container(border=True):
                st.markdown(f"**{source}**  ")
                st.markdown(f"<span class='tiny-muted'>{published}</span>", unsafe_allow_html=True)
                st.markdown(f"[{title}]({url})")
                if summary:
                    st.caption(summary)

with digest_tab:
    st.markdown("### Delivery preview")
    st.download_button(
        "Download markdown digest",
        data=payload["markdown"],
        file_name="market_snapshot.md",
        mime="text/markdown",
        use_container_width=True,
    )
    st.code(payload["markdown"], language="markdown")
