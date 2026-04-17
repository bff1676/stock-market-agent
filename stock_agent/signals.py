from __future__ import annotations

from datetime import date, datetime

FORM_PRIORITIES = {
    "SC 13D": (95, "High"),
    "SC 13D/A": (92, "High"),
    "SC 13G": (78, "Medium"),
    "SC 13G/A": (75, "Medium"),
    "4": (80, "Medium"),
    "4/A": (76, "Medium"),
    "13F-HR": (65, "Medium"),
    "13F-HR/A": (62, "Medium"),
    "497": (45, "Low"),
    "497K": (50, "Low"),
    "485BPOS": (45, "Low"),
    "N-CSR": (58, "Medium"),
    "N-CSRS": (58, "Medium"),
    "N-CEN": (48, "Low"),
    "N-PX": (52, "Low"),
    "NPORT-P": (55, "Medium"),
    "NPORT-EX": (50, "Low"),
}


def age_penalty(filing_date: str) -> int:
    try:
        filed = datetime.strptime(filing_date, "%Y-%m-%d").date()
    except ValueError:
        return 0

    days_old = max((date.today() - filed).days, 0)

    if days_old <= 3:
        return 0
    if days_old <= 7:
        return 5
    if days_old <= 14:
        return 10
    if days_old <= 30:
        return 18
    return 25



def score_filing(form: str, filing_date: str) -> tuple[int, str]:
    base_score, label = FORM_PRIORITIES.get(form, (50, "Low"))
    score = max(base_score - age_penalty(filing_date), 0)

    if score >= 85:
        label = "High"
    elif score >= 60:
        label = "Medium"
    else:
        label = "Low"

    return score, label
