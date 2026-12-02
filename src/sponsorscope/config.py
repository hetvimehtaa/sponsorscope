"""Project paths and settings. Secrets are read from .env and never logged."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
EVAL = DATA / "eval"
CACHE = DATA / "cache"
DOCS = ROOT / "docs"
DB_PATH = PROCESSED / "sponsorscope.duckdb"
MANIFEST = DATA / "manifest.md"
REGISTER_CSV = RAW / "sponsor_register.csv"

load_dotenv(ROOT / ".env")


def get_secret(name: str) -> str:
    """Return a secret from the environment or raise without revealing anything."""
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} is missing or empty in .env")
    return value


def has_secret(name: str) -> bool:
    return bool(os.getenv(name, "").strip())
