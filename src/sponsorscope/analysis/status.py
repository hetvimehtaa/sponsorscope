"""Which skills method fed the analysis, and whether results are preliminary."""

from __future__ import annotations

import json

from sponsorscope.config import PROCESSED


def skills_banner() -> list[str]:
    """Report lines naming the skills method; flags preliminary runs."""
    f = PROCESSED / "phase3_summary.json"
    if not f.exists():
        return []
    s = json.loads(f.read_text())
    if s.get("preliminary"):
        return [
            f"> **Preliminary: {s['final']} skills.** Skill tags come from the {s['final']} "
            "extractor because the Gemini free-tier quota ran out before the chosen LLM "
            "extractor tagged every ad. These numbers will be replaced.",
            "",
        ]
    return [
        f"Skill tags: `{s['final']}` extractor (see `docs/skills_evaluation.md`, decision D9).",
        "",
    ]
