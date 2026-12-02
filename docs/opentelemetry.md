# OpenTelemetry policy spans

Short note for later. Decision: [ADR 0011](adr/0011-opentelemetry-policy-spans.md).

## Two trails, one decision

```text
POST /v1/agent/act  (or /v1/chat, /v1/a2a)
        |
        v
  write_audit()
        |
        +-- JSON line on stdout          --> compliance / Log Analytics
        |
        +-- span policy.decision         --> operators / APM
              attributes:
                governance.rule
                governance.decision
                governance.request_id
                governance.prompt_sha256
                (agent/tool/caller when present)
```

The span does **not** carry the prompt text. Same rule as the audit log.

A real OpenAI call also adds token totals by caller (`GET /v1/admin/costs`). When Langfuse keys are set, the same totals are posted as a generation. The prompt is not included. Decision: [ADR 0015](adr/0015-langfuse-beside-audit.md).

## Config

| Env | Meaning |
|---|---|
| `OTEL_SERVICE_NAME` | Defaults to `ai-governance-gateway` |
| `OTEL_CONSOLE_EXPORTER` | `1` (default) prints spans to stderr; `0` disables |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | If set, also export via OTLP/HTTP |
| `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` | If both are set, post usage to Langfuse. `LANGFUSE_HOST` defaults to `https://cloud.langfuse.com` |

## Code

| Path | Role |
|---|---|
| `app/telemetry.py` | Tracer setup + `record_policy_decision` |
| `app/cost.py` | In-memory token totals by caller, priced at the gpt-4o-mini list price |
| `app/langfuse.py` | Optional ingestion of those totals. No prompt text |
| `app/main.py` | Calls setup at import; `write_audit` records the span |
| `tests/test_telemetry.py` | Asserts rule id and status on an in-memory exporter |
