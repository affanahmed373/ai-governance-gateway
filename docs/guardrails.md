# Guardrails

Input checks that run after agent and model policy, before the model call.

## Prompt injection

Two gates, OR’d together ([ADR 0012](adr/0012-ml-prompt-injection-classifier.md)):

1. **Regex heuristics** in `app/guardrails.py` (`INJECTION_PATTERNS`) — fast, exact phrases.
2. **ML classifier** in `app/injection_classifier.py` — pure-Python TF-IDF + logistic regression fitted at process start from `config/prompt_injection_labels.yaml` (no sklearn).

Either gate produces the same deny: HTTP 400 `prompt_injection_detected`, audit rule `prompt_injection`.

| Env | Meaning |
|---|---|
| `GATEWAY_INJECTION_ML` (or `gateway-injection-ml`) | `0` / `false` / `off` disables the ML gate. Default on. |
| `GATEWAY_INJECTION_ML_THRESHOLD` | Score cut-off (default `0.5`). |

CI reports precision and recall of the ML score on the held-out `eval` split (`test_injection_classifier_precision_recall`). The labelled set is small and demo-grade. A separate attack list runs against the HTTP API in CI (`tests/test_redteam.py`, [ADR 0016](adr/0016-red-team-cases-in-ci.md)): listed injections are denied before any model call, and an email, phone, and IBAN in an allowed prompt are masked. That list is not a full red-team engagement.

## PII masking

Email, phone, and IBAN patterns are replaced with `[EMAIL]`, `[PHONE]`, `[IBAN]` before the model call. OpenAI receives that masked text ([ADR 0013](adr/0013-openai-behind-allowed-chat.md)). The same replacement runs on the model answer before chat, an agent action, or an A2A artifact returns it ([ADR 0017](adr/0017-mask-model-output.md)). The audit log stores a SHA-256 of the prompt, not the text or the answer.
