# ADR 0015: Langfuse generations beside the audit log

- Status: Accepted
- Date: 2026-12-02

## Context

The roadmap asks for Langfuse traces and a per-team cost report. The gateway already writes a JSON audit line and an OpenTelemetry `policy.decision` span. Replacing either with Langfuse would drop the compliance record. The public demo has no Langfuse project, and the prompt must not be sent to a third party.

The Langfuse SDK pulls a larger dependency tree. This process only needs the public ingestion API.

## Decision

- After a real OpenAI call, add the token counts to an in-memory total grouped by the audit caller. That caller is the team in this skeleton. Dollars use the gpt-4o-mini list price ($0.15 / 1M input, $0.60 / 1M output) and are an estimate, not a bill.
- `GET /v1/admin/costs` returns those totals. It uses the same admin gate as the other admin routes.
- When `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are set, POST a trace and a generation to `{LANGFUSE_HOST}/api/public/ingestion`. The body has the team, the model, and the token counts. It does not have the prompt. Default host is `https://cloud.langfuse.com`.
- A Langfuse HTTP failure is logged and the user still gets the model answer.
- A stub answer and a denied call add nothing. The JSON audit line and the OpenTelemetry span are unchanged.

## Consequences

+ Cost is visible on the admin API without a Langfuse account. Langfuse is an optional copy of the same numbers.
+ The public demo stays quiet: no keys, no ingestion, no spend row for stub answers.
- Totals live in memory on one replica and reset when the Container App scales to zero.
- The price table is the gpt-4o-mini list price only. Another upstream model would need its own rate.
