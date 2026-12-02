"""Per-caller cost from real OpenAI usage, and a Langfuse trace that omits the prompt."""

import json

import httpx
from fastapi.testclient import TestClient

from app.approval import admin_token
from app.cost import cost_store
from app.main import app

client = TestClient(app)
ADMIN = {"X-Admin-Token": admin_token()}
CHAT = {
    "model": "gpt-4o-mini-eu",
    "prompt": "Do you ship to Berlin? mail me at buyer@example.com",
    "environment": "dev",
    "data_class": "internal",
    "caller": "cloth-shop-agent",
}


class _Response:
    def __init__(self, status_code: int, payload: dict):
        self.status_code = status_code
        self._payload = payload

    def json(self) -> dict:
        return self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("err", request=httpx.Request("POST", "https://langfuse.test"), response=httpx.Response(self.status_code))


def _openai_ok() -> _Response:
    return _Response(
        200,
        {
            "choices": [{"message": {"content": "Yes, we ship to Berlin."}}],
            "usage": {"prompt_tokens": 20, "completion_tokens": 10},
        },
    )


def test_stub_call_does_not_add_cost():
    response = client.post("/v1/chat", json=CHAT)
    assert response.status_code == 200
    assert response.json()["backend"] == "stub"
    assert cost_store.report() == []


def test_denied_call_does_not_add_cost(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    def fail_post(*_args, **_kwargs):
        raise AssertionError("openai should not be called")

    monkeypatch.setattr("app.model_backend.httpx.post", fail_post)
    response = client.post("/v1/chat", json={**CHAT, "model": "experimental-model"})
    assert response.status_code == 403
    assert cost_store.report() == []


def test_openai_usage_is_summed_by_caller(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr("app.model_backend.httpx.post", lambda *a, **k: _openai_ok())
    first = client.post("/v1/chat", json=CHAT)
    second = client.post("/v1/chat", json={**CHAT, "caller": "team-a"})
    assert first.status_code == 200
    assert second.status_code == 200
    report = client.get("/v1/admin/costs", headers=ADMIN)
    assert report.status_code == 200
    body = report.json()
    assert body["currency"] == "USD"
    by_team = {item["team"]: item for item in body["items"]}
    assert by_team["cloth-shop-agent"]["calls"] == 1
    assert by_team["cloth-shop-agent"]["prompt_tokens"] == 20
    assert by_team["cloth-shop-agent"]["completion_tokens"] == 10
    assert by_team["team-a"]["calls"] == 1
    # 20 * 0.15/1e6 + 10 * 0.60/1e6 = 0.000009
    assert by_team["cloth-shop-agent"]["estimated_usd"] == 0.000009


def test_langfuse_trace_has_usage_and_no_prompt(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-test")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-test")
    monkeypatch.setenv("LANGFUSE_HOST", "https://langfuse.test")
    captured: dict = {}

    def fake_post(url, **kwargs):
        if "api.openai.com" in url:
            return _openai_ok()
        captured["url"] = url
        captured["json"] = kwargs["json"]
        return _Response(200, {"successes": []})

    monkeypatch.setattr("app.model_backend.httpx.post", fake_post)
    monkeypatch.setattr("app.langfuse.httpx.post", fake_post)
    response = client.post("/v1/chat", json=CHAT)
    assert response.status_code == 200
    assert captured["url"] == "https://langfuse.test/api/public/ingestion"
    posted = json.dumps(captured["json"])
    assert "buyer@example.com" not in posted
    assert "Do you ship" not in posted
    generation = captured["json"]["batch"][1]["body"]
    assert generation["usage"]["promptTokens"] == 20
    assert generation["usage"]["completionTokens"] == 10
    assert generation["metadata"]["team"] == "cloth-shop-agent"
    assert "prompt" not in generation
