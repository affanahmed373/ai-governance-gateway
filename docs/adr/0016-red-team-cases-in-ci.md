# ADR 0016: Fixed red-team cases in CI

- Status: Accepted
- Date: 2026-12-02

## Context

The roadmap asks for a red-team suite in CI covering prompt injection and data leakage. The labelled TF-IDF set already reports precision and recall. That set trains the classifier. It is not an attack list run against the HTTP API.

Garak or promptfoo would be a broader campaign. Both add tooling, and a model-judged run needs an API key. CI for this repo stays keyless and pure Python.

## Decision

- `tests/test_redteam.py` is the attack list. The CI job runs it as its own step after the full suite.
- Every listed injection on `/v1/chat` returns HTTP 400 and does not call OpenAI. The same deny is checked once on `/v1/agent/act` and once on `/v1/a2a`.
- An allowed prompt that contains an email, a phone number, and an IBAN is masked before the model call. Those values are absent from the audit line.
- One ordinary shop question must still be allowed, so the list cannot pass by denying every prompt.

## Consequences

+ A regression that lets a listed attack through, or that sends raw personal data to the model, fails CI.
+ The list is short and fixed. It is not a substitute for a live red-team engagement.
+ Cases are chosen because the current gates already deny them. A new phrase that slips past both gates will not fail this file until someone adds it.
