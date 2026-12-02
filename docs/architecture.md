# Architecture

## Components

- **API layer**: Azure API Management (or Container Apps ingress) with Entra ID authentication.
- **Gateway service**: FastAPI app that enforces policy, runs guardrails and routes to models.
- **Model registry**: `config/approved_models.yaml` (in production: a database or registry with an approval workflow).
- **Agent policy**: `config/agent_policy.yaml`. Approved agents, tools, purposes, peers, and step budget. Rules: [governing-rules.md](governing-rules.md). The same policy governs A2A tasks on `POST /v1/a2a`.
- **Model backends**: OpenAI chat completions for registry id `gpt-4o-mini-eu` when `OPENAI_API_KEY` is set ([ADR 0013](adr/0013-openai-behind-allowed-chat.md)). When `AZURE_OPENAI_API_KEY` is set, that same id calls Azure OpenAI only if `AZURE_OPENAI_REGION` matches the registry region ([ADR 0018](adr/0018-azure-openai-region-pin.md)). No key keeps the stub. On-prem stays in the registry as `local-llama-onprem`.
- **Observability**: JSON audit log to stdout / Log Analytics; OpenTelemetry `policy.decision` spans; optional Langfuse generations and a per-caller cost total ([ADR 0015](adr/0015-langfuse-beside-audit.md)).
- **Secrets**: Azure Key Vault, accessed via managed identity.

## Request flow

1. Caller presents an Entra ID access token when `GATEWAY_ENTRA_TENANT_ID` and `GATEWAY_ENTRA_AUDIENCE` are set. The gateway checks RS256, issuer, audience, and expiry, then sets `caller` from the token and requires app role `Gateway.Caller` or `Gateway.Admin` ([ADR 0014](adr/0014-optional-entra-access-tokens.md)). With those variables unset, the demo keeps the declared `caller` and the shared admin token.
2. Policy engine checks: model is approved, allowed in this environment, allowed for the data class, and hosted in an allowed region.
3. Input guardrails: prompt-injection regex heuristics plus a pure-Python TF-IDF classifier ([ADR 0012](adr/0012-ml-prompt-injection-classifier.md), [guardrails.md](guardrails.md)), then PII masking. CI runs a fixed attack list against chat, one agent action, and one A2A task ([ADR 0016](adr/0016-red-team-cases-in-ci.md)).
4. An allowed request is routed to the backend. For `provider: openai`, an Azure OpenAI key sends the masked prompt to the configured deployment when the declared region matches the registry ([ADR 0018](adr/0018-azure-openai-region-pin.md)). Otherwise `OPENAI_API_KEY` uses `api.openai.com` ([ADR 0013](adr/0013-openai-behind-allowed-chat.md)). No key keeps the stub.
5. Output guardrails: the model answer is masked with the same email, phone, and IBAN replacement before it is returned on chat, an agent action, or an A2A artifact ([ADR 0017](adr/0017-mask-model-output.md)).
6. Audit record is written (no raw PII; hashes and metadata). The same decision also emits an OpenTelemetry `policy.decision` span ([ADR 0011](adr/0011-opentelemetry-policy-spans.md)).

`multi-cloud-retail-agent` uses this path when `LLM_PROVIDER=gateway`: every LLM `generate()` is `POST /v1/chat` with caller `cloth-shop-agent`. Decision: [ADR 0006](adr/0006-retail-agent-via-chat.md).

The public demo image listens on port 7860 and opens on `/docs` with allow/deny examples. It runs on Azure Container Apps with `min_replicas = 0`, pulls its image from `ghcr.io`, and sends stdout, including the audit JSON lines, to Log Analytics. The open demo caps clients at 30 requests/minute and 4000 prompt characters ([ADR 0009](adr/0009-public-demo-abuse-limits.md)). Decision: [ADR 0008](adr/0008-azure-container-apps-demo.md), which supersedes the Hugging Face choice in ADR 0007.

The TypeScript admin console in `web/` calls the same API (approvals, audit, explain). It is meant to sit on Vercel with `GATEWAY_CORS_ORIGINS` limited to that origin. Walkthrough: [admin-console.md](admin-console.md).

## Agent action flow

`POST /v1/agent/act` applies the checks in [governing-rules.md](governing-rules.md) before the model policy and input guardrails above.

1. Agent is registered and approved for this environment.
2. Purpose is allowed and not prohibited. Non-public data has a declared lawful basis and an allowed model region. `restricted` data is denied.
3. Caller is named. The tool is allow-listed. Code execution is denied unless the prompt is arithmetic the sandbox can run ([ADR 0019](adr/0019-arithmetic-code-sandbox.md)). High-impact tools need a signed `approval_token` ([ADR 0010](adr/0010-signed-approval-tokens.md)). The step is inside the budget. A target agent must be an allowed peer.
4. Model policy and input guardrails run.
5. The response names the agent and the decision. The audit record adds agent, tool, purpose, and rule, and still stores a prompt hash.

## A2A task flow

`POST /v1/a2a` accepts an A2A JSON-RPC `SendMessage`. `params.tenant` is the target agent. Metadata carries the caller agent and the same governance fields as an agent action. The gateway runs the agent-action checks, then the model policy and input guardrails. The response is a task in `TASK_STATE_COMPLETED` or `TASK_STATE_REJECTED`. The audit record adds `caller_agent` and `target_agent`. Decision: [ADR 0005](adr/0005-govern-a2a-with-agent-policy.md).

Agent cards are published at `/.well-known/agent-card.json` (the gateway) and `/v1/a2a/agents/{agent_id}/agent-card.json` (one registered agent).

## Environments and gates

| Env | Purpose | Gate to promote |
|---|---|---|
| Dev | Experiments | Unit tests pass |
| UAT | Validation | Eval suite + security tests pass, review sign-off |
| Prod | Live | Approved model, ADR recorded, rollback plan, monitoring in place |

## Non-functional goals

Resilience (retries, fallback model), scalability (stateless service, autoscale), cost control (per-team budgets and usage logs), and operability (health endpoints, alerts, runbooks).
