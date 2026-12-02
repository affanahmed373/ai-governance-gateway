"""Entra access tokens replace the declared caller when the feature is switched on."""

import base64
import json
import logging
import time

import pytest
import rsa
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
TENANT = "11111111-1111-1111-1111-111111111111"
AUDIENCE = "api://ai-governance-gateway"
ISSUER = f"https://login.microsoftonline.com/{TENANT}/v2.0"


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _jwk(key: rsa.PublicKey) -> str:
    modulus = _b64url(key.n.to_bytes((key.n.bit_length() + 7) // 8, "big"))
    exponent = _b64url(key.e.to_bytes((key.e.bit_length() + 7) // 8, "big"))
    return json.dumps({"kty": "RSA", "alg": "RS256", "n": modulus, "e": exponent})


def _token(private: rsa.PrivateKey, roles, name="buyer@shop.example", alg="RS256", **overrides):
    now = int(time.time())
    header = _b64url(json.dumps({"alg": alg, "typ": "JWT"}).encode())
    payload = {
        "aud": AUDIENCE,
        "iss": ISSUER,
        "exp": now + 600,
        "preferred_username": name,
        "oid": "oid-1",
        "roles": roles,
    }
    payload.update(overrides)
    body = _b64url(json.dumps(payload).encode())
    signing_input = f"{header}.{body}".encode()
    if alg == "RS256":
        signature = _b64url(rsa.sign(signing_input, private, "SHA-256"))
    else:
        signature = _b64url(b"not-rsa")
    return f"{header}.{body}.{signature}"


@pytest.fixture(scope="module")
def keypair():
    public, private = rsa.newkeys(2048)
    return public, private


@pytest.fixture
def entra_on(monkeypatch, keypair):
    _public, private = keypair
    monkeypatch.setenv("GATEWAY_ENTRA_TENANT_ID", TENANT)
    monkeypatch.setenv("GATEWAY_ENTRA_AUDIENCE", AUDIENCE)
    monkeypatch.setenv("GATEWAY_ENTRA_JWK", _jwk(_public))
    return private


def _chat(token=None, caller="anonymous"):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return client.post(
        "/v1/chat",
        headers=headers,
        json={
            "model": "gpt-4o-mini-eu",
            "prompt": "Do you ship to Berlin?",
            "environment": "dev",
            "data_class": "internal",
            "caller": caller,
        },
    )


def test_missing_bearer_is_401(entra_on):
    response = _chat()
    assert response.status_code == 401
    assert response.json()["detail"] == "entra_token_required"


def test_bad_signature_is_401(entra_on):
    _other_public, other_private = rsa.newkeys(2048)
    response = _chat(_token(other_private, ["Gateway.Caller"]))
    assert response.status_code == 401
    assert response.json()["detail"] == "entra_token_invalid"


def test_wrong_algorithm_is_401(entra_on):
    response = _chat(_token(entra_on, ["Gateway.Caller"], alg="HS256"))
    assert response.status_code == 401
    assert response.json()["detail"] == "entra_token_invalid"


def test_missing_role_is_403(entra_on):
    response = _chat(_token(entra_on, []))
    assert response.status_code == 403
    assert response.json()["detail"] == "role_not_allowed"


def test_token_caller_replaces_anonymous_body(entra_on, caplog):
    caplog.set_level(logging.INFO, logger="audit")
    response = _chat(_token(entra_on, ["Gateway.Caller"]), caller="anonymous")
    assert response.status_code == 200
    record = json.loads(caplog.records[-1].message)
    assert record["caller"] == "buyer@shop.example"
    assert record["decision"] == "allowed"


def test_admin_role_opens_admin_routes_without_shared_token(entra_on):
    token = _token(entra_on, ["Gateway.Admin"], name="reviewer@shop.example")
    response = client.get("/v1/admin/models", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    ids = {item["id"] for item in response.json()["items"]}
    assert "gpt-4o-mini-eu" in ids


def test_caller_role_cannot_open_admin_routes(entra_on):
    token = _token(entra_on, ["Gateway.Caller"])
    response = client.get("/v1/admin/models", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403
    assert response.json()["detail"] == "role_not_allowed"


def test_a2a_uses_token_caller(entra_on):
    token = _token(entra_on, ["Gateway.Caller"], name="team-a")
    response = client.post(
        "/v1/a2a",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "jsonrpc": "2.0",
            "id": "1",
            "method": "SendMessage",
            "params": {
                "tenant": "cloth-catalog-agent",
                "message": {
                    "messageId": "m1",
                    "role": "ROLE_USER",
                    "parts": [{"text": "Draft a caption."}],
                },
                "metadata": {
                    "caller_agent": "cloth-shop-agent",
                    "tool": "draft_caption",
                    "model": "gpt-4o-mini-eu",
                    "purpose": "catalog_post",
                    "lawful_basis": "contract",
                    "environment": "prod",
                    "data_class": "public",
                    "caller": "anonymous",
                    "step": 1,
                },
            },
        },
    )
    assert response.status_code == 200
    task = response.json()["result"]["task"]
    assert task["status"]["state"] == "TASK_STATE_COMPLETED"
