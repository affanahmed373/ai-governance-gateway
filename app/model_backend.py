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


def answer_for(model_id: str, masked_prompt: str, registry: dict, stub: str) -> tuple[str, str]:
    """Return (text, backend). Backend is `openai` or `stub`."""
    text = _openai_completion(model_id, masked_prompt, registry)
    if text is None:
        return stub, "stub"
    return text, "openai"


def _openai_completion(model_id: str, masked_prompt: str, registry: dict) -> str | None:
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
        content = response.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise ModelBackendError("openai_empty_response") from exc
    if not isinstance(content, str) or not content.strip():
        raise ModelBackendError("openai_empty_response")
    return content
