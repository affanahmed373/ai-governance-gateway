"""Upstream model call after policy and guardrails have allowed the request.

`gpt-4o-mini-eu` is the registry id the cloth shop sends. The HTTP call uses
`upstream_model` (`gpt-4o-mini` on api.openai.com). No key means the historical
stub, so the public demo and CI do not need a model credential. Denied
requests never reach this module.
"""

import os

import httpx

OPENAI_CHAT_URL = "https://api.openai.com/v1/chat/completions"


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


def answer_for(model_id: str, masked_prompt: str, registry: dict, stub: str) -> ModelResult:
    """Return the model text. Backend is `openai` or `stub`."""
    completed = _openai_completion(model_id, masked_prompt, registry)
    if completed is None:
        return ModelResult(stub, "stub")
    return completed


def _openai_completion(model_id: str, masked_prompt: str, registry: dict) -> ModelResult | None:
    model = registry.get(model_id) or {}
    if model.get("provider") != "openai":
        return None
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return None
    upstream = str(model.get("upstream_model") or model_id)
    timeout = float(os.getenv("GATEWAY_OPENAI_TIMEOUT", "25"))
    try:
        response = httpx.post(
            OPENAI_CHAT_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": upstream,
                "messages": [{"role": "user", "content": masked_prompt}],
            },
            timeout=timeout,
        )
    except httpx.HTTPError as exc:
        raise ModelBackendError("openai_unreachable") from exc
    if response.status_code != 200:
        raise ModelBackendError("openai_http_error")
    try:
        payload = response.json()
        content = payload["choices"][0]["message"]["content"]
        usage = payload.get("usage") or {}
        prompt_tokens = int(usage.get("prompt_tokens") or 0)
        completion_tokens = int(usage.get("completion_tokens") or 0)
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise ModelBackendError("openai_empty_response") from exc
    if not isinstance(content, str) or not content.strip():
        raise ModelBackendError("openai_empty_response")
    return ModelResult(content, "openai", prompt_tokens, completion_tokens)
