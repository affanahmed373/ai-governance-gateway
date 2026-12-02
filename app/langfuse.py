"""Best-effort Langfuse generations for real model calls.

Off unless both keys are set. The body is usage and the caller, never the
prompt. A Langfuse outage does not fail the gateway request. The JSON audit
line and the OpenTelemetry span stay in place.
"""

from __future__ import annotations

import base64
import logging
import os
import uuid
from datetime import UTC, datetime

import httpx

logger = logging.getLogger(__name__)


def _env(*names: str) -> str:
    for name in names:
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    return ""


def langfuse_enabled() -> bool:
    return bool(_public_key() and _secret_key())


def _public_key() -> str:
    return _env("langfuse-public-key", "LANGFUSE_PUBLIC_KEY")


def _secret_key() -> str:
    return _env("langfuse-secret-key", "LANGFUSE_SECRET_KEY")


def _host() -> str:
    return _env("langfuse-host", "LANGFUSE_HOST") or "https://cloud.langfuse.com"


def emit_generation(
    *,
    request_id: str,
    team: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    estimated_usd: float,
) -> None:
    if not langfuse_enabled():
        return
    now = datetime.now(UTC).isoformat()
    trace_id = request_id or str(uuid.uuid4())
    batch = {
        "batch": [
            {
                "id": str(uuid.uuid4()),
                "type": "trace-create",
                "timestamp": now,
                "body": {
                    "id": trace_id,
                    "name": "gateway.model",
                    "userId": team,
                    "metadata": {"team": team, "model": model},
                },
            },
            {
                "id": str(uuid.uuid4()),
                "type": "generation-create",
                "timestamp": now,
                "body": {
                    "id": f"{trace_id}-gen",
                    "traceId": trace_id,
                    "name": "openai.chat",
                    "model": model,
                    "usage": {
                        "promptTokens": prompt_tokens,
                        "completionTokens": completion_tokens,
                        "total": prompt_tokens + completion_tokens,
                    },
                    "metadata": {"team": team, "estimated_usd": estimated_usd},
                },
            },
        ]
    }
    token = base64.b64encode(f"{_public_key()}:{_secret_key()}".encode()).decode()
    try:
        response = httpx.post(
            f"{_host().rstrip('/')}/api/public/ingestion",
            headers={"Authorization": f"Basic {token}"},
            json=batch,
            timeout=5.0,
        )
        response.raise_for_status()
    except httpx.HTTPError:
        logger.warning("langfuse_ingestion_failed request_id=%s", trace_id)
