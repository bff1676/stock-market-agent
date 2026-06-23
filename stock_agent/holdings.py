from __future__ import annotations

import pandas as pd


def pick_distinct_13f_filings(filings: pd.DataFrame, count: int = 2) -> list[dict]:
    if filings.empty:
        return []

    picks: list[dict] = []
    seen_report_dates: set[str] = set()

    for row in filings.sort_values(["filing_date", "acceptance_datetime"], ascending=[False, False]).to_dict(orient="records"):
        report_date = row.get("report_date") or row.get("filing_date") or ""
        if report_date in seen_report_dates:
            continue
        picks.append(row)
        seen_report_dates.add(report_date)
        if len(picks) >= count:
            break

    return picks


def compare_holdings(current_df: pd.DataFrame, previous_df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    current = _prepare_holdings(current_df)
    previous = _prepare_holdings(previous_df)

    current_prefixed = current.rename(columns=lambda col: f"current_{col}" if col != "position_key" else col)
    previous_prefixed = previous.rename(columns=lambda col: f"previous_{col}" if col != "position_key" else col)

    merged = previous_prefixed.merge(current_prefixed, on="position_key", how="outer", indicator=True)

    merged["issuer"] = merged["current_name_of_issuer"].fillna(merged["previous_name_of_issuer"])
    merged["title_of_class"] = merged["current_title_of_class"].fillna(merged["previous_title_of_class"])
    merged["cusip"] = merged["current_cusip"].fillna(merged["previous_cusip"])

    for column in ["value", "shares", "value_thousands", "voting_sole", "voting_shared", "voting_none"]:
        merged[f"current_{column}"] = merged.get(f"current_{column}", 0).fillna(0)
        merged[f"previous_{column}"] = merged.get(f"previous_{column}", 0).fillna(0)

    merged["status"] = merged["_merge"].map(
        {
            "right_only": "New",
            "left_only": "Exited",
            "both": "Held",
        }
    ).astype(str)
    merged["value_change"] = merged["current_value"] - merged["previous_value"]
    merged["shares_change"] = merged["current_shares"] - merged["previous_shares"]
    merged["value_change_pct"] = merged.apply(_value_change_pct, axis=1)

    held_mask = merged["status"] == "Held"
    merged.loc[held_mask & (merged["value_change"] > 0), "status"] = "Increased"
    merged.loc[held_mask & (merged["value_change"] < 0), "status"] = "Reduced"
    merged.loc[held_mask & (merged["value_change"] == 0), "status"] = "Unchanged"

    merged["current_value_m"] = (merged["current_value"] / 1_000_000).round(2)
    merged["previous_value_m"] = (merged["previous_value"] / 1_000_000).round(2)
    merged["value_change_m"] = (merged["value_change"] / 1_000_000).round(2)

    merged = merged.sort_values(["status", "current_value", "previous_value"], ascending=[True, False, False]).reset_index(drop=True)

    summary = {
        "current_positions": int(len(current)),
        "previous_positions": int(len(previous)),
        "new_positions": int((merged["status"] == "New").sum()),
        "exited_positions": int((merged["status"] == "Exited").sum()),
        "increased_positions": int((merged["status"] == "Increased").sum()),
        "reduced_positions": int((merged["status"] == "Reduced").sum()),
        "total_current_value": int(current["value"].sum()),
        "total_previous_value": int(previous["value"].sum()),
        "net_value_change": int(current["value"].sum() - previous["value"].sum()),
    }

    display_columns = [
        "issuer",
        "title_of_class",
        "cusip",
        "status",
        "previous_value_m",
        "current_value_m",
        "value_change_m",
        "value_change_pct",
        "previous_shares",
        "current_shares",
        "shares_change",
    ]

    return merged[display_columns], summary


def _prepare_holdings(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(
            columns=["position_key", "name_of_issuer", "title_of_class", "cusip", "value", "value_thousands", "shares"]
        )

    prepared = df.copy()
    prepared["name_of_issuer"] = prepared["name_of_issuer"].fillna("").astype(str).str.strip()
    prepared["title_of_class"] = prepared["title_of_class"].fillna("").astype(str).str.strip()
    prepared["cusip"] = prepared["cusip"].fillna("").astype(str).str.strip()

    fallback_key = (
        prepared["name_of_issuer"].str.upper().str.replace(r"\s+", " ", regex=True)
        + "|"
        + prepared["title_of_class"].str.upper().str.replace(r"\s+", " ", regex=True)
    )
    prepared["position_key"] = prepared["cusip"].where(prepared["cusip"] != "", fallback_key)

    numeric_columns = ["value", "value_thousands", "shares", "voting_sole", "voting_shared", "voting_none"]
    for column in numeric_columns:
        prepared[column] = pd.to_numeric(prepared.get(column, 0), errors="coerce").fillna(0)

    grouped = (
        prepared.groupby("position_key", as_index=False)
        .agg(
            {
                "name_of_issuer": "first",
                "title_of_class": "first",
                "cusip": "first",
                "value": "sum",
                "value_thousands": "sum",
                "shares": "sum",
                "voting_sole": "sum",
                "voting_shared": "sum",
                "voting_none": "sum",
            }
        )
        .sort_values("value", ascending=False)
        .reset_index(drop=True)
    )

    return grouped


def _value_change_pct(row: pd.Series) -> float | None:
    previous_value = row.get("previous_value", 0) or 0
    if previous_value <= 0:
        return None
    return round((row.get("value_change", 0) / previous_value) * 100, 2)
