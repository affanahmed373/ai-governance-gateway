"""Upstream model call after policy and guardrails have allowed the request.

`gpt-4o-mini-eu` is the registry id the cloth shop sends. With
`AZURE_OPENAI_API_KEY` set, the call goes to Azure OpenAI in the region named
by `AZURE_OPENAI_REGION`, which must match the registry region. Otherwise
`OPENAI_API_KEY` calls api.openai.com. No key means the historical stub, so
the public demo and CI do not need a model credential. Denied requests never
reach this module.
"""

import os
from urllib.parse import quote, urlparse

import httpx

OPENAI_CHAT_URL = "https://api.openai.com/v1/chat/completions"
RESIDENCY_REGIONS = frozenset({"westeurope", "northeurope", "on-prem"})
BILLABLE_BACKENDS = frozenset({"openai", "azure-openai"})
_DEFAULT_API_VERSION = "2024-10-21"


class ModelBackendError(Exception):
    """The approved upstream failed. The policy decision was already allow."""


class ModelResult:
    def __init__(
        self,
        text: str,
        backend: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
    ) -> None:
        self.text = text
        self.backend = backend
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens


def is_billable(backend: str) -> bool:
    return backend in BILLABLE_BACKENDS


def answer_for(model_id: str, masked_prompt: str, registry: dict, stub: str) -> ModelResult:
    """Return the model text. Backend is `azure-openai`, `openai`, or `stub`."""
    model = registry.get(model_id) or {}
    if model.get("provider") == "openai" and _azure_key():
        return _azure_completion(model, masked_prompt)
    completed = _openai_completion(model, masked_prompt)
    if completed is None:
        return ModelResult(stub, "stub")
    return completed


def _env(*names: str) -> str:
    for name in names:
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    return ""


def _azure_key() -> str:
    return _env("AZURE_OPENAI_API_KEY", "azure-openai-api-key")


def _timeout() -> float:
    raw = _env("GATEWAY_OPENAI_TIMEOUT", "gateway-openai-timeout") or "25"
    return float(raw)


def _openai_completion(model: dict, masked_prompt: str) -> ModelResult | None:
    if model.get("provider") != "openai":
        return None
    api_key = _env("OPENAI_API_KEY")
    if not api_key:
        return None
    upstream = str(model.get("upstream_model") or model.get("id") or "gpt-4o-mini")
    try:
        response = httpx.post(
            OPENAI_CHAT_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": upstream,
                "messages": [{"role": "user", "content": masked_prompt}],
            },
            timeout=_timeout(),
        )
    except httpx.HTTPError as exc:
        raise ModelBackendError("openai_unreachable") from exc
    return _completion_from(response, "openai")


def _azure_completion(model: dict, masked_prompt: str) -> ModelResult:
    region = _env("AZURE_OPENAI_REGION", "azure-openai-region")
    registry_region = str(model.get("region") or "")
    if region != registry_region or region not in RESIDENCY_REGIONS:
        raise ModelBackendError("azure_region_mismatch")
    endpoint = _env("AZURE_OPENAI_ENDPOINT", "azure-openai-endpoint").rstrip("/")
    deployment = _env("AZURE_OPENAI_DEPLOYMENT", "azure-openai-deployment")
    api_version = _env("AZURE_OPENAI_API_VERSION", "azure-openai-api-version") or _DEFAULT_API_VERSION
    if not _https_origin(endpoint) or not deployment:
        raise ModelBackendError("azure_not_configured")
    url = (
        f"{endpoint}/openai/deployments/{quote(deployment, safe='')}"
        f"/chat/completions?api-version={api_version}"
    )
    try:
        response = httpx.post(
            url,
            headers={"api-key": _azure_key()},
            json={"messages": [{"role": "user", "content": masked_prompt}]},
            timeout=_timeout(),
        )
    except httpx.HTTPError as exc:
        raise ModelBackendError("azure_unreachable") from exc
    return _completion_from(response, "azure-openai")


def _https_origin(endpoint: str) -> bool:
    parsed = urlparse(endpoint)
    return (
        parsed.scheme == "https"
        and bool(parsed.hostname)
        and not parsed.username
        and not parsed.password
        and parsed.path in ("", "/")
        and not parsed.query
    )


def _completion_from(response: httpx.Response, backend: str) -> ModelResult:
    if response.status_code != 200:
        raise ModelBackendError(f"{backend}_http_error")
    try:
        payload = response.json()
        content = payload["choices"][0]["message"]["content"]
        usage = payload.get("usage") or {}
        prompt_tokens = int(usage.get("prompt_tokens") or 0)
        completion_tokens = int(usage.get("completion_tokens") or 0)
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise ModelBackendError(f"{backend}_empty_response") from exc
    if not isinstance(content, str) or not content.strip():
        raise ModelBackendError(f"{backend}_empty_response")
    return ModelResult(content, backend, prompt_tokens, completion_tokens)
