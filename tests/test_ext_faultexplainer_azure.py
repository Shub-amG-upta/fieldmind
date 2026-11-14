"""The Azure sender sends FaultExplainer's own settings and nothing else, reads the key from the environment only,
and the spending guard stops a run. No network: urlopen is replaced."""
from __future__ import annotations

import io
import json

from bench import ext_faultexplainer as X


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_azure_body_is_faultexplainers_call():
    b = X.azure_body("hello")
    assert b == {"messages": [{"role": "user", "content": "hello"}], "temperature": 0, "seed": 12345}


def test_post_azure_uses_env_and_records_the_served_model(monkeypatch):
    seen = {}

    def fake(req, timeout):
        seen["url"], seen["headers"], seen["body"] = req.full_url, dict(req.header_items()), json.loads(req.data)
        return _Resp(json.dumps({"model": "gpt-4o-2024-11-20", "system_fingerprint": "fp_x",
                                 "choices": [{"message": {"content": "IDV(6)"}, "finish_reason": "stop"}]}).encode())

    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://x.openai.azure.com/")
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT", "gpt4o")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "secret-key")
    monkeypatch.setattr(X.urllib.request, "urlopen", fake)
    d = X._post_azure("ignored", "prompt text", 1400, 30)
    assert seen["url"].startswith("https://x.openai.azure.com/openai/deployments/gpt4o/chat/completions?api-version=")
    assert seen["headers"].get("Api-key") == "secret-key" and "max_tokens" not in seen["body"]
    assert d["timings"] == {"served_model": "gpt-4o-2024-11-20", "system_fingerprint": "fp_x"}


def test_max_calls_stops_the_run_and_the_key_is_never_written(monkeypatch, tmp_path):
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "secret-key")
    doc = {"requests": [{"id": i, "fault": 5, "prompts": {"eval": "x\\n1. IDV(1) a\\n2. IDV(2) b"}} for i in range(3)]}
    calls = []

    def post(url, text, mt, to):
        calls.append(text)
        return {"choices": [{"message": {"content": "IDV(1)"}, "finish_reason": "stop"}], "_latency_ms": 1.0}

    monkeypatch.setattr(X, "reorder", lambda p, order: (p, {}))
    out = tmp_path / "rows.jsonl"
    msg = X.run(doc, "u", "m", "lab", str(out), forms=["eval"], names={"original"}, post=post, max_calls=2)
    assert len(calls) == 2 and "stopped at --max-calls" in msg
    assert "secret-key" not in out.read_text()


def test_post_github_sends_the_model_and_bearer_token_and_a_429_stops_without_a_row(monkeypatch, tmp_path):
    import urllib.error
    seen = {}

    def ok(req, timeout):
        seen["url"], seen["headers"], seen["body"] = req.full_url, dict(req.header_items()), json.loads(req.data)
        return _Resp(json.dumps({"model": "gpt-4o-2024-11-20",
                                 "choices": [{"message": {"content": "IDV(6)"}, "finish_reason": "stop"}]}).encode())

    monkeypatch.setenv("GITHUB_TOKEN", "gh-secret")
    monkeypatch.setattr(X.urllib.request, "urlopen", ok)
    d = X._post_github("u", "prompt", 1400, 30)
    assert seen["url"] == X.GITHUB_ENDPOINT and seen["headers"].get("Authorization") == "Bearer gh-secret"
    assert seen["body"] == {"model": X.GITHUB_MODEL, **X.azure_body("prompt")}
    assert d["timings"]["served_model"] == "gpt-4o-2024-11-20"

    def limited(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, io.BytesIO(b"rate limit"))

    monkeypatch.setattr(X.urllib.request, "urlopen", limited)
    monkeypatch.setattr(X, "reorder", lambda p, order: (p, {}))
    doc = {"requests": [{"id": i, "fault": 5, "prompts": {"eval": "x"}} for i in range(3)]}
    out = tmp_path / "rows.jsonl"
    msg = X.run(doc, "u", "m", "lab", str(out), forms=["eval"], names={"original"}, post=X._post_github)
    assert "rate limit" in msg and (not out.exists() or out.read_text() == "")
    assert "gh-secret" not in msg


def test_post_openai_sends_the_snapshot_and_settings_and_stops_on_429(monkeypatch, tmp_path):
    import urllib.error
    seen = {}

    def ok(req, timeout):
        seen["url"], seen["headers"], seen["body"] = req.full_url, dict(req.header_items()), json.loads(req.data)
        return _Resp(json.dumps({"model": "gpt-4o-2024-08-06", "system_fingerprint": "fp_y",
                                 "choices": [{"message": {"content": "IDV(6)"}, "finish_reason": "stop"}]}).encode())

    monkeypatch.setenv("OPENAI_API_KEY", "sk-secret")
    monkeypatch.setattr(X.urllib.request, "urlopen", ok)
    d = X._post_openai("u", "prompt", 1400, 30)
    assert seen["url"] == "https://api.openai.com/v1/chat/completions"
    assert seen["headers"].get("Authorization") == "Bearer sk-secret"
    assert seen["body"] == {"model": "gpt-4o-2024-08-06", "messages": [{"role": "user", "content": "prompt"}],
                            "temperature": 0, "seed": 12345}
    assert d["timings"]["served_model"] == "gpt-4o-2024-08-06"

    def quota(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, io.BytesIO(b"insufficient_quota"))

    monkeypatch.setattr(X.urllib.request, "urlopen", quota)
    monkeypatch.setattr(X, "reorder", lambda p, order: (p, {}))
    out = tmp_path / "rows.jsonl"
    msg = X.run({"requests": [{"id": 0, "fault": 5, "prompts": {"eval": "x"}}]}, "u", "m", "lab", str(out),
                forms=["eval"], names={"original"}, post=X._post_openai)
    assert "rate limit" in msg and (not out.exists() or out.read_text() == "") and "sk-secret" not in msg
