from __future__ import annotations

import os
from typing import Iterable

import pandas as pd
import requests

INVESTOR_FORMS = [
    "13F-HR",
    "13F-HR/A",
    "SC 13D",
    "SC 13D/A",
    "SC 13G",
    "SC 13G/A",
    "4",
    "4/A",
]

FUND_FORMS = [
    "497",
    "497K",
    "485BPOS",
    "N-CSR",
    "N-CSRS",
    "N-CEN",
    "N-PX",
    "NPORT-P",
    "NPORT-EX",
]


class SecClient:
    def __init__(self, user_agent: str | None = None, timeout: int = 20):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": user_agent
                or os.getenv("OPENCLAW_STOCK_AGENT_USER_AGENT")
                or "OpenClaw Stock Agent ben@example.com",
                "Accept-Encoding": "gzip, deflate",
                "Host": "data.sec.gov",
            }
        )

    def fetch_submissions(self, cik: str) -> dict:
        normalized = f"{int(str(cik).strip()):010d}"
        url = f"https://data.sec.gov/submissions/CIK{normalized}.json"
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def recent_filings(self, cik: str, forms: Iterable[str] | None = None, limit: int = 25) -> pd.DataFrame:
        forms = set(forms or INVESTOR_FORMS)
        payload = self.fetch_submissions(cik)
        recent = payload.get("filings", {}).get("recent", {})

        df = pd.DataFrame(
            {
                "form": recent.get("form", []),
                "filing_date": recent.get("filingDate", []),
                "accession_number": recent.get("accessionNumber", []),
                "primary_document": recent.get("primaryDocument", []),
                "primary_doc_description": recent.get("primaryDocDescription", []),
                "report_date": recent.get("reportDate", []),
                "acceptance_datetime": recent.get("acceptanceDateTime", []),
            }
        )

        if df.empty:
            return df

        df = df[df["form"].isin(forms)].copy()
        if df.empty:
            return df

        cik_path = str(int(str(cik).strip()))
        df["sec_url"] = df.apply(
            lambda row: self._filing_url(cik_path, row["accession_number"], row["primary_document"]), axis=1
        )
        df = df.sort_values(["filing_date", "acceptance_datetime"], ascending=False)
        return df.head(limit).reset_index(drop=True)

    @staticmethod
    def _filing_url(cik_path: str, accession_number: str, primary_document: str) -> str:
        accession_no_dashes = accession_number.replace("-", "")
        return f"https://www.sec.gov/Archives/edgar/data/{cik_path}/{accession_no_dashes}/{primary_document}"
