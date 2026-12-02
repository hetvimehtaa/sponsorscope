"""Append-only provenance log in data/manifest.md."""

from __future__ import annotations

from datetime import UTC, datetime

from sponsorscope.config import MANIFEST


def record(section: str, lines: list[str]) -> None:
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    if not MANIFEST.exists():
        MANIFEST.write_text("# Data manifest\n\nProvenance of every dataset in data/.\n")
    stamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    body = "\n".join(f"- {line}" for line in lines)
    with MANIFEST.open("a") as fh:
        fh.write(f"\n## {section} (recorded {stamp})\n\n{body}\n")
