"""Remove recruiter personal data (emails, phone numbers, named contacts) from ad text."""

from __future__ import annotations

import re

EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
# UK numbers: +44 / 0044 / 0 followed by 9-10 digits with optional spaces, dashes or brackets.
PHONE = re.compile(r"(?:(?:\+|00)44\s?\(?0?\)?|\(?0)(?:[\s\-()]*\d){9,10}\b")
URL_WITH_EMAILISH = re.compile(r"mailto:\S+", re.I)
CONTACT_NAME = re.compile(
    r"(?i)\b(contact|call|email|speak to|ask for|reach out to)\s+"
    r"(?-i:[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})"
)


def redact(text: str | None) -> str:
    if not text:
        return ""
    text = URL_WITH_EMAILISH.sub("[EMAIL]", text)
    text = EMAIL.sub("[EMAIL]", text)
    text = PHONE.sub("[PHONE]", text)
    text = CONTACT_NAME.sub(lambda m: f"{m.group(1)} [NAME]", text)
    return text
