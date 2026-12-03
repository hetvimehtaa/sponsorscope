"""Single entry point for every LLM step (review-band adjudication, LLM skill extraction,
answer generation, LLM judge).

Provider is chosen by config:
  - "gemini" when GEMINI_API_KEY is set in .env (override with LLM_PROVIDER=none)
  - "none" otherwise: LLM steps must be SKIPPED and recorded as "not run: no LLM key".
    This module never fabricates or stubs outputs.

All calls are cached on disk (data/cache/llm/) and token use is appended to
data/cache/llm/usage.jsonl so cost can be reported in PROGRESS.md.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel
from tenacity import Retrying, retry_if_exception, stop_after_attempt, wait_exponential

from sponsorscope.config import CACHE, has_secret

LLM_CACHE = CACHE / "llm"
SKIP_NOTE = "not run: no LLM key"
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


QUOTA_NOTE = "not run: LLM daily quota exhausted"


def _daily_quota(exc: BaseException) -> bool:
    """A per-day free-tier quota error (429 RESOURCE_EXHAUSTED ... PerDay)."""
    msg = str(exc)
    return "RESOURCE_EXHAUSTED" in msg and ("PerDay" in msg or "per day" in msg)


def _transient(exc: BaseException) -> bool:
    """Rate limits, overload (429, 5xx) and dropped connections are retried; others are raised."""
    if _daily_quota(exc):
        return False  # resets hours later: retrying only wastes time
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    if code in (429, 500, 502, 503, 504):
        return True
    names = {c.__name__ for c in type(exc).__mro__}
    transport = (
        "RemoteProtocolError",
        "ConnectError",
        "ReadError",
        "WriteError",
        "ReadTimeout",
        "ConnectTimeout",
        "TimeoutException",
        "TransportError",
        "NetworkError",
        "ConnectionError",
        "TimeoutError",
    )
    return any(n in names for n in transport)


_WAIT = wait_exponential(multiplier=4, min=5, max=120)


def _call_with_retry(backend, prompt, model, schema, attempts: int = 8):
    """Retry transient errors with exponential backoff (5 s to 120 s between attempts)."""
    for attempt in Retrying(
        retry=retry_if_exception(_transient),
        wait=_WAIT,
        stop=stop_after_attempt(attempts),
        reraise=True,
    ):
        with attempt:
            return backend(prompt, model, schema)


class LLMUnavailable(RuntimeError):
    """Raised when an LLM step is requested but provider is 'none'."""


class LLMQuotaExhausted(LLMUnavailable):
    """Raised when the provider's daily quota is used up; callers fall back like no-key."""


class Backend(Protocol):
    def __call__(
        self, prompt: str, model: str, schema: type[BaseModel] | None
    ) -> tuple[str, dict]: ...


def resolve_provider() -> str:
    forced = os.getenv("LLM_PROVIDER", "").strip().lower()
    if forced in {"none", "gemini"}:
        return forced if forced == "none" or has_secret("GEMINI_API_KEY") else "none"
    return "gemini" if has_secret("GEMINI_API_KEY") else "none"


def _gemini_backend() -> Backend:
    from google import genai
    from google.genai import types

    from sponsorscope.config import get_secret

    # A hard per-request timeout, so a dropped connection is retried instead of hanging forever.
    timeout_ms = int(os.environ.get("LLM_TIMEOUT_S", "180")) * 1000
    client = genai.Client(
        api_key=get_secret("GEMINI_API_KEY"), http_options=types.HttpOptions(timeout=timeout_ms)
    )

    def call(prompt: str, model: str, schema: type[BaseModel] | None) -> tuple[str, dict]:
        cfg = types.GenerateContentConfig(temperature=0)
        if schema is not None:
            cfg.response_mime_type = "application/json"
            cfg.response_schema = schema
        resp = client.models.generate_content(model=model, contents=prompt, config=cfg)
        u = resp.usage_metadata
        usage = {
            "input_tokens": getattr(u, "prompt_token_count", 0) or 0,
            "output_tokens": getattr(u, "candidates_token_count", 0) or 0,
        }
        return resp.text or "", usage

    return call


@dataclass
class LLMClient:
    provider: str = field(default_factory=resolve_provider)
    model: str = DEFAULT_MODEL
    cache_dir: Path = LLM_CACHE
    min_interval: float = 4.0  # free-tier friendly throttle
    attempts: int = 8  # interactive callers (assistant, API) use fewer
    backend: Backend | None = None
    _last: float = 0.0

    def __post_init__(self) -> None:
        if self.provider == "gemini" and self.backend is None:
            self.backend = _gemini_backend()

    def __repr__(self) -> str:
        return f"LLMClient(provider={self.provider!r}, model={self.model!r})"

    @property
    def available(self) -> bool:
        return self.provider != "none" and self.backend is not None

    def _key(self, task: str, prompt: str, schema: type[BaseModel] | None) -> Path:
        schema_sig = json.dumps(schema.model_json_schema(), sort_keys=True) if schema else ""
        h = hashlib.sha256(f"{self.model}|{task}|{schema_sig}|{prompt}".encode()).hexdigest()
        return self.cache_dir / task / f"{h}.json"

    def generate(self, task: str, prompt: str, schema: type[BaseModel] | None = None) -> Any:
        """Return text, or a validated schema instance when schema is given."""
        if not self.available:
            raise LLMUnavailable(f"{task}: {SKIP_NOTE}")
        path = self._key(task, prompt, schema)
        if path.exists():
            text = json.loads(path.read_text())["text"]
        else:
            wait = self.min_interval - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            t0 = time.perf_counter()
            try:
                text, usage = _call_with_retry(
                    self.backend, prompt, self.model, schema, self.attempts
                )
            except Exception as exc:
                if _daily_quota(exc):
                    raise LLMQuotaExhausted(f"{task}: {QUOTA_NOTE} ({self.model})") from exc
                raise
            latency = time.perf_counter() - t0
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"text": text}))
            with (self.cache_dir / "usage.jsonl").open("a") as fh:
                fh.write(
                    json.dumps(
                        {
                            "ts": datetime.now(UTC).isoformat(),
                            "task": task,
                            "model": self.model,
                            "latency_s": round(latency, 3),
                            **usage,
                        }
                    )
                    + "\n"
                )
        return schema.model_validate_json(text) if schema else text


def usage_summary(cache_dir: Path = LLM_CACHE) -> dict:
    path = cache_dir / "usage.jsonl"
    if not path.exists():
        return {"calls": 0, "input_tokens": 0, "output_tokens": 0}
    rows = [json.loads(line) for line in path.read_text().splitlines() if line]
    return {
        "calls": len(rows),
        "input_tokens": sum(r.get("input_tokens", 0) for r in rows),
        "output_tokens": sum(r.get("output_tokens", 0) for r in rows),
    }


class _Ping(BaseModel):
    ok: bool


def first_available(models: list[str], attempts: int = 3) -> LLMClient:
    """Return a client for the first model that answers a tiny probe (for overloaded models).
    Falls back to the last model without probing; provider 'none' is returned unchanged."""
    for m in models[:-1]:
        c = LLMClient(model=m)
        if not c.available:
            return c
        for _ in range(attempts):
            try:
                c.backend("Return JSON with ok=true.", m, _Ping)
                return c
            except Exception as exc:  # noqa: BLE001
                if not _transient(exc):
                    break
                time.sleep(10)
    return LLMClient(model=models[-1])
