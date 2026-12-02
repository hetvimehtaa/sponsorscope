"""Download the Home Office Worker and Temporary Worker sponsor register from GOV.UK.

Source: https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers
(Contains public sector information licensed under the Open Government Licence v3.0.)
"""

from __future__ import annotations

import hashlib
import re

import requests

from sponsorscope.config import REGISTER_CSV
from sponsorscope.manifest import record

CONTENT_API = (
    "https://www.gov.uk/api/content/government/publications/register-of-licensed-sponsors-workers"
)
PAGE_URL = "https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers"


def find_csv_attachment(content: dict) -> dict:
    for att in content.get("details", {}).get("attachments", []):
        url = att.get("url", "")
        if url.lower().endswith(".csv") and "worker" in att.get("title", "").lower():
            return att
    raise ValueError("No Worker register CSV attachment found on the GOV.UK page")


def register_date_from_url(url: str) -> str | None:
    m = re.search(r"(\d{4}-\d{2}-\d{2})\.csv$", url)
    return m.group(1) if m else None


def download(force: bool = False) -> None:
    if REGISTER_CSV.exists() and not force:
        print(f"Register already present: {REGISTER_CSV} (use force=True to refresh)")
        return
    meta = requests.get(CONTENT_API, timeout=30)
    meta.raise_for_status()
    att = find_csv_attachment(meta.json())
    resp = requests.get(att["url"], timeout=120)
    resp.raise_for_status()
    REGISTER_CSV.parent.mkdir(parents=True, exist_ok=True)
    REGISTER_CSV.write_bytes(resp.content)
    n_rows = resp.content.count(b"\n") - 1
    record(
        "Sponsor register",
        [
            f"File: data/raw/sponsor_register.csv ({len(resp.content):,} bytes, ~{n_rows:,} rows)",
            f"Register date (from file name): {register_date_from_url(att['url'])}",
            f"GOV.UK page last updated: {meta.json().get('public_updated_at')}",
            f"Source page: {PAGE_URL}",
            f"Attachment URL: {att['url']}",
            f"SHA-256: {hashlib.sha256(resp.content).hexdigest()}",
            "Licence: Open Government Licence v3.0 (Home Office)",
        ],
    )
    print(f"Saved {REGISTER_CSV} ({len(resp.content):,} bytes)")


if __name__ == "__main__":
    download()
