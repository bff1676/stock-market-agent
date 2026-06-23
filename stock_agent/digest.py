from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd


def build_digest(snapshot: dict[str, Any]) -> dict[str, Any]:
    indices_df = pd.DataFrame(snapshot.get("indices", []))
    gainers_df = pd.DataFrame(snapshot.get("gainers", []))
    losers_df = pd.DataFrame(snapshot.get("losers", []))
    news_df = pd.DataFrame(snapshot.get("news", []))

    markdown = _build_markdown(snapshot)

    return {
        "markdown": markdown,
        "indices": indices_df,
        "gainers": gainers_df,
        "losers": losers_df,
        "news": news_df,
        "tone": snapshot.get("tone", ""),
        "news_summary": snapshot.get("news_summary", []),
    }


def _build_markdown(snapshot: dict[str, Any]) -> str:
    generated_at = snapshot.get("generated_at")
    generated_label = _format_generated_at(generated_at)

    lines = [
        "# End of Day Market Snapshot",
        f"Generated: {generated_label}",
        "",
    ]

    tone = snapshot.get("tone")
    if tone:
        lines.extend([f"**Market tone:** {tone}", ""])

    min_market_cap = snapshot.get("min_market_cap")
    if min_market_cap:
        lines.extend([f"**Mover filter:** market cap >= {_fmt_money_human(min_market_cap)}", ""])

    lines.append("## Major indexes")
    for index in snapshot.get("indices", []):
        lines.append(
            f"- **{index['display_name']}**: {_fmt_number(index['value'])} "
            f"({_fmt_signed(index['change'])}, {_fmt_pct(index['pct_change'])})"
        )

    lines.extend(["", "## Top 5 gainers"])
    gainers = snapshot.get("gainers", [])
    if gainers:
        for mover in gainers:
            lines.append(
                f"- **{mover['symbol']}** ({mover['name']}): {_fmt_pct(mover['change_pct'])} to {_fmt_price(mover['price'])} "
                f"| Vol {_fmt_human(mover.get('volume'))} | Mkt Cap {_fmt_money_human(mover.get('market_cap'))}"
            )
    else:
        lines.append("- No gainers could be parsed from the upstream source.")

    lines.extend(["", "## Top 5 losers"])
    losers = snapshot.get("losers", [])
    if losers:
        for mover in losers:
            lines.append(
                f"- **{mover['symbol']}** ({mover['name']}): {_fmt_pct(mover['change_pct'])} to {_fmt_price(mover['price'])} "
                f"| Vol {_fmt_human(mover.get('volume'))} | Mkt Cap {_fmt_money_human(mover.get('market_cap'))}"
            )
    else:
        lines.append("- No losers could be parsed from the upstream source.")

    lines.extend(["", "## Market news summary"])
    for bullet in snapshot.get("news_summary", []):
        lines.append(f"- {bullet}")

    lines.extend(["", "## Notable headlines"])
    news = snapshot.get("news", [])
    if news:
        for article in news:
            published = article.get("published_at") or ""
            suffix = f" ({published})" if published else ""
            lines.append(f"- **{article.get('source', 'Source')}**: {article.get('title', '').strip()}{suffix}")
    else:
        lines.append("- No market headlines could be parsed from the current sources.")

    return "\n".join(lines)


def _format_generated_at(value: Any) -> str:
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %I:%M %p ET")
    return str(value or "Unknown")


def _fmt_number(value: float | int | None) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):,.2f}"


def _fmt_signed(value: float | int | None) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):+,.2f}"


def _fmt_pct(value: float | int | None) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):+,.2f}%"


def _fmt_price(value: float | int | None) -> str:
    if value is None:
        return "n/a"
    price = float(value)
    if abs(price) >= 10:
        return f"${price:,.2f}"
    if abs(price) >= 1:
        return f"${price:,.3f}"
    return f"${price:,.4f}"


def _fmt_human(value: float | int | None) -> str:
    if value is None:
        return "n/a"
    number = float(value)
    abs_number = abs(number)
    for threshold, suffix in ((1_000_000_000_000, "T"), (1_000_000_000, "B"), (1_000_000, "M"), (1_000, "K")):
        if abs_number >= threshold:
            return f"{number / threshold:,.2f}{suffix}"
    if number.is_integer():
        return f"{int(number):,}"
    return f"{number:,.2f}"



def _fmt_money_human(value: float | int | None) -> str:
    formatted = _fmt_human(value)
    return formatted if formatted == "n/a" else f"${formatted}"
