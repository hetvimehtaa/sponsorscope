"""Employer-name normalisation for matching ads to the sponsor register."""

from __future__ import annotations

import re
import unicodedata

LEGAL_SUFFIXES = {
    "ltd", "limited", "plc", "llp", "llc", "lp", "inc", "incorporated", "corp",
    "corporation", "co", "company", "gmbh", "sa", "ag", "bv", "uk", "gb", "the",
}  # fmt: skip
TRADING_AS = re.compile(r"\s+(?:t/a|t\.a\.|trading as)\s+", re.I)
NON_ALNUM = re.compile(r"[^a-z0-9 ]+")
WS = re.compile(r"\s+")


def normalise_name(name: str | None) -> str:
    if not name:
        return ""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    s = s.replace("&", " and ").replace("+", " and ")
    s = re.sub(r"\(.*?\)", " ", s)  # bracketed notes, e.g. "(UK)"
    s = NON_ALNUM.sub(" ", s)
    tokens = [t for t in s.split() if t not in LEGAL_SUFFIXES]
    return WS.sub(" ", " ".join(tokens)).strip()


def name_variants(name: str | None) -> list[str]:
    """Normalised forms of a register name, splitting 'X t/a Y' into both names."""
    if not name:
        return []
    parts = TRADING_AS.split(name)
    out = []
    for p in [name, *parts] if len(parts) > 1 else [name]:
        n = normalise_name(p)
        if n and n not in out:
            out.append(n)
    return out


def block_key(normalised: str) -> str:
    """Blocking key: first token (candidate pairs must share it)."""
    return normalised.split(" ", 1)[0] if normalised else ""
