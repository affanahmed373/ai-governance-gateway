"""Estimated model spend by caller.

The caller is the team in this skeleton. Figures use the published gpt-4o-mini
list price and are not an invoice. The JSON audit log stays the compliance
record. Langfuse, when configured, receives the same totals without the prompt.
"""

from __future__ import annotations

from threading import Lock

# USD per token. gpt-4o-mini list price: $0.15 / 1M input, $0.60 / 1M output.
_INPUT_USD_PER_TOKEN = 0.15 / 1_000_000
_OUTPUT_USD_PER_TOKEN = 0.60 / 1_000_000


def estimate_usd(prompt_tokens: int, completion_tokens: int) -> float:
    return (prompt_tokens * _INPUT_USD_PER_TOKEN) + (completion_tokens * _OUTPUT_USD_PER_TOKEN)


class CostStore:
    def __init__(self) -> None:
        self._rows: dict[str, dict[str, int]] = {}
        self._lock = Lock()

    def add(self, team: str, prompt_tokens: int, completion_tokens: int) -> None:
        with self._lock:
            row = self._rows.setdefault(
                team,
                {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0},
            )
            row["calls"] += 1
            row["prompt_tokens"] += prompt_tokens
            row["completion_tokens"] += completion_tokens

    def report(self) -> list[dict]:
        with self._lock:
            items = [
                {
                    "team": team,
                    "calls": row["calls"],
                    "prompt_tokens": row["prompt_tokens"],
                    "completion_tokens": row["completion_tokens"],
                    "estimated_usd": round(
                        estimate_usd(row["prompt_tokens"], row["completion_tokens"]),
                        8,
                    ),
                }
                for team, row in self._rows.items()
            ]
        return sorted(items, key=lambda item: item["team"])

    def clear(self) -> None:
        with self._lock:
            self._rows.clear()


cost_store = CostStore()


def note_model_call(
    *,
    request_id: str,
    team: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
) -> None:
    """Count one real model call and, when keys exist, tell Langfuse."""
    cost_store.add(team, prompt_tokens, completion_tokens)
    from app.langfuse import emit_generation

    emit_generation(
        request_id=request_id,
        team=team,
        model=model,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        estimated_usd=estimate_usd(prompt_tokens, completion_tokens),
    )
