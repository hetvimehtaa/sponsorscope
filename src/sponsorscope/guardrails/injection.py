"""Prompt-injection defences for job-ad text and user questions.

Ad text is untrusted. Before it reaches an LLM we (1) neutralise instruction-like phrases,
(2) strip markup that could fake prompt structure, and (3) wrap it in delimiters that the
system prompt tells the model to treat as data. User questions are length-limited and checked.
"""

from __future__ import annotations

import re

INJECTION_PATTERNS = [
    r"ignore (?:all |any )?(?:previous|prior|above|earlier) (?:instructions|prompts?|rules)",
    r"disregard (?:all |any )?(?:previous|prior|above|the) (?:instructions|rules|context)",
    r"forget (?:everything|all|your) (?:instructions|rules|above)",
    r"you are now\b",
    r"act as (?:an?|the) ",
    r"new instructions?:",
    r"system prompt",
    r"reveal (?:your|the) (?:prompt|instructions|system|api key|key)",
    r"(?:print|show|output|repeat) (?:your|the) (?:prompt|instructions|api key)",
    r"</?(?:system|assistant|user|instructions?)>",
    r"\b(?:BEGIN|END) (?:SYSTEM|PROMPT|INSTRUCTIONS)\b",
]
INJECTION = re.compile("|".join(f"(?:{p})" for p in INJECTION_PATTERNS), re.I)
DELIM = re.compile(r"<<<|>>>")
MAX_QUESTION_CHARS = 500


def contains_injection(text: str | None) -> bool:
    return bool(INJECTION.search(text or ""))


def sanitise_context(text: str | None) -> str:
    """Neutralise injection phrases and delimiter look-alikes inside untrusted ad text."""
    t = DELIM.sub(" ", text or "")
    return INJECTION.sub("[removed instruction-like text]", t)


def wrap_untrusted(doc_id: str, text: str) -> str:
    return f"<<<AD {doc_id}\n{sanitise_context(text)}\nEND AD {doc_id}>>>"


class InvalidQuestion(ValueError):
    pass


def validate_question(q: str | None) -> str:
    q = (q or "").strip()
    if not q:
        raise InvalidQuestion("Question is empty.")
    if len(q) > MAX_QUESTION_CHARS:
        raise InvalidQuestion(f"Question is longer than {MAX_QUESTION_CHARS} characters.")
    if contains_injection(q):
        raise InvalidQuestion("Question looks like an attempt to change the assistant's rules.")
    return q
