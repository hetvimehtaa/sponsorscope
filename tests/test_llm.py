"""LLM interface tests with a fake backend (synthetic outputs; no network, no key)."""

import pytest
from pydantic import BaseModel

from sponsorscope import llm


class Verdict(BaseModel):
    same_entity: bool


def test_provider_none_without_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    assert llm.resolve_provider() == "none"
    client = llm.LLMClient()
    assert not client.available
    with pytest.raises(llm.LLMUnavailable, match="not run: no LLM key"):
        client.generate("adjudicate", "prompt")


def test_forced_none_even_with_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setenv("LLM_PROVIDER", "none")
    assert llm.resolve_provider() == "none"


def test_cache_and_usage(tmp_path):
    calls = []

    def fake(prompt, model, schema):
        calls.append(prompt)
        return '{"same_entity": true}', {"input_tokens": 10, "output_tokens": 3}

    c = llm.LLMClient(provider="fake", cache_dir=tmp_path, min_interval=0, backend=fake)
    assert c.generate("adjudicate", "p1", Verdict).same_entity is True
    assert c.generate("adjudicate", "p1", Verdict).same_entity is True
    assert len(calls) == 1
    assert llm.usage_summary(tmp_path) == {"calls": 1, "input_tokens": 10, "output_tokens": 3}


def test_transient_errors_retried(tmp_path, monkeypatch):
    monkeypatch.setattr(llm, "_WAIT", lambda *a, **k: 0)

    class Busy(Exception):
        code = 503

    state = {"n": 0}

    def flaky(prompt, model, schema):
        state["n"] += 1
        if state["n"] < 3:
            raise Busy()
        return "ok", {"input_tokens": 1, "output_tokens": 1}

    c = llm.LLMClient(provider="fake", cache_dir=tmp_path, min_interval=0, backend=flaky)
    assert c.generate("t", "p") == "ok" and state["n"] == 3


def test_transient_connection_errors():
    """Synthetic exceptions only (unit test)."""
    from sponsorscope.llm import _transient

    class RemoteProtocolError(Exception):
        pass

    assert _transient(RemoteProtocolError("Server disconnected"))
    assert _transient(ConnectionResetError())
    assert not _transient(ValueError("bad schema"))


def test_daily_quota_not_retried_and_raises_quota(tmp_path):
    """Synthetic exception only (unit test)."""
    import pytest

    from sponsorscope.llm import LLMClient, LLMQuotaExhausted, _transient

    class ClientError(Exception):
        code = 429

    err = ClientError("429 RESOURCE_EXHAUSTED quotaId GenerateRequestsPerDayPerProjectPerModel")
    assert not _transient(err)

    def backend(prompt, model, schema):
        raise err

    client = LLMClient(provider="gemini", cache_dir=tmp_path, min_interval=0, backend=backend)
    with pytest.raises(LLMQuotaExhausted):
        client.generate("t", "p")
