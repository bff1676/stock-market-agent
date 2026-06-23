from __future__ import annotations

import os
from typing import Iterable
import xml.etree.ElementTree as ET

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

    def filing_directory_items(self, cik: str, accession_number: str) -> list[dict]:
        cik_path = str(int(str(cik).strip()))
        accession_no_dashes = accession_number.replace("-", "")
        url = f"https://www.sec.gov/Archives/edgar/data/{cik_path}/{accession_no_dashes}/index.json"
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        payload = response.json()
        return payload.get("directory", {}).get("item", [])

    def information_table_url(self, cik: str, accession_number: str, primary_document: str = "") -> str | None:
        cik_path = str(int(str(cik).strip()))
        accession_no_dashes = accession_number.replace("-", "")
        base_url = f"https://www.sec.gov/Archives/edgar/data/{cik_path}/{accession_no_dashes}"
        primary_basename = (primary_document or "").split("/")[-1].lower()

        items = self.filing_directory_items(cik, accession_number)
        xml_candidates = [item.get("name", "") for item in items if item.get("name", "").lower().endswith(".xml")]

        preferred = [name for name in xml_candidates if name.lower() != primary_basename]
        fallback = [name for name in xml_candidates if name.lower() == primary_basename]

        for name in preferred + fallback:
            url = f"{base_url}/{name}"
            try:
                response = self.session.get(url, timeout=self.timeout)
                response.raise_for_status()
                root = ET.fromstring(response.content)
            except (requests.RequestException, ET.ParseError):
                continue

            if self._strip_namespace(root.tag) == "informationTable":
                return url

        return None

    def fetch_information_table(self, cik: str, accession_number: str, primary_document: str = "") -> pd.DataFrame:
        url = self.information_table_url(cik, accession_number, primary_document)
        if not url:
            raise ValueError("Could not locate a 13F information table XML file for this filing")

        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        root = ET.fromstring(response.content)

        rows: list[dict] = []
        namespace = {"ns": root.tag.split("}")[0].strip("{")} if root.tag.startswith("{") else {}

        for info in root.findall("ns:infoTable", namespace) if namespace else root.findall("infoTable"):
            issuer = self._find_text(info, "ns:nameOfIssuer", namespace)
            title = self._find_text(info, "ns:titleOfClass", namespace)
            cusip = self._find_text(info, "ns:cusip", namespace)
            value_thousands = self._to_number(self._find_text(info, "ns:value", namespace))
            shares = self._to_number(self._find_text(info, "ns:shrsOrPrnAmt/ns:sshPrnamt", namespace))
            shares_type = self._find_text(info, "ns:shrsOrPrnAmt/ns:sshPrnamtType", namespace)
            put_call = self._find_text(info, "ns:putCall", namespace)
            discretion = self._find_text(info, "ns:investmentDiscretion", namespace)
            other_manager = self._find_text(info, "ns:otherManager", namespace)
            voting_sole = self._to_number(self._find_text(info, "ns:votingAuthority/ns:Sole", namespace))
            voting_shared = self._to_number(self._find_text(info, "ns:votingAuthority/ns:Shared", namespace))
            voting_none = self._to_number(self._find_text(info, "ns:votingAuthority/ns:None", namespace))

            rows.append(
                {
                    "name_of_issuer": issuer,
                    "title_of_class": title,
                    "cusip": cusip,
                    "value_thousands": value_thousands,
                    "value": value_thousands * 1000,
                    "shares": shares,
                    "shares_type": shares_type,
                    "put_call": put_call,
                    "investment_discretion": discretion,
                    "other_manager": other_manager,
                    "voting_sole": voting_sole,
                    "voting_shared": voting_shared,
                    "voting_none": voting_none,
                    "information_table_url": url,
                }
            )

        return pd.DataFrame(rows)

    @staticmethod
    def _find_text(node: ET.Element, path: str, namespace: dict[str, str]) -> str:
        try:
            found = node.find(path, namespace)
        except SyntaxError:
            found = None
        if found is None or found.text is None:
            return ""
        return found.text.strip()

    @staticmethod
    def _to_number(value: str) -> int:
        value = (value or "").replace(",", "").strip()
        if not value:
            return 0
        try:
            return int(float(value))
        except ValueError:
            return 0

    @staticmethod
    def _strip_namespace(tag: str) -> str:
        return tag.split("}", 1)[-1]

    @staticmethod
    def _filing_url(cik_path: str, accession_number: str, primary_document: str) -> str:
        accession_no_dashes = accession_number.replace("-", "")
        return f"https://www.sec.gov/Archives/edgar/data/{cik_path}/{accession_no_dashes}/{primary_document}"
