# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versions below are the product history. Git tags start at the next release.

Promotion from Dev to UAT to Prod is described in [docs/architecture.md](docs/architecture.md). Model onboarding and retirement are in [docs/model-onboarding.md](docs/model-onboarding.md).

## [Unreleased]

### Changed

- Admin console UX: numbered 3-step guide on every page, playground scenario presets (needs approval / allowed / peer denied), clearer Approvals and Audit copy with next-step links after deny or approve.

### Added

- `run_code` evaluates one arithmetic expression after a signed approval token and does not call the model. Imports, calls, and other syntax stay denied. See [ADR 0019](docs/adr/0019-arithmetic-code-sandbox.md).
- Enterprise Terraform defines private endpoints for Key Vault and the container registry, keeps the Log Analytics workspace, and includes Defender for Cloud plans that stay off unless `enable_defender` is true. The public demo stack is unchanged. See [ADR 0020](docs/adr/0020-private-enterprise-stack.md).
- Azure OpenAI for registry id `gpt-4o-mini-eu` when `AZURE_OPENAI_API_KEY` is set. The call is sent only if `AZURE_OPENAI_REGION` matches the registry region (`westeurope`). A mismatch is HTTP 502 and does not fall through to public OpenAI. With the Azure key unset, `OPENAI_API_KEY` is unchanged and no key still returns the stub. See [ADR 0018](docs/adr/0018-azure-openai-region-pin.md).
- Model answers are masked before they leave the gateway. An email, phone, or IBAN in a chat response, an agent action, or an A2A artifact is replaced with `[EMAIL]`, `[PHONE]`, or `[IBAN]`. See [ADR 0017](docs/adr/0017-mask-model-output.md).
- CI red-team step `tests/test_redteam.py`. Listed prompt injections on chat, one agent action, and one A2A task are denied before any model call. An allowed prompt's email, phone, and IBAN are masked and kept out of the audit line. One ordinary shop question must still pass. See [ADR 0016](docs/adr/0016-red-team-cases-in-ci.md).
- Per-caller token totals after a real OpenAI call, priced at the gpt-4o-mini list price and returned by `GET /v1/admin/costs`. When `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are set, the same totals are posted to Langfuse without the prompt. The JSON audit line and the OpenTelemetry span stay. Stub and denied calls add nothing. See [ADR 0015](docs/adr/0015-langfuse-beside-audit.md).
- Optional Entra access-token check. Set `GATEWAY_ENTRA_TENANT_ID` and `GATEWAY_ENTRA_AUDIENCE` and chat, agent, and A2A calls need a Bearer token with role `Gateway.Caller` or `Gateway.Admin`. The audit caller is the token identity. Admin routes accept role `Gateway.Admin`. Unset, the demo still uses the declared caller and `X-Admin-Token`. See [ADR 0014](docs/adr/0014-optional-entra-access-tokens.md).
- Allowed `POST /v1/chat` (and the same allow path on `/v1/agent/act` and A2A) calls OpenAI `gpt-4o-mini` for registry id `gpt-4o-mini-eu` when `OPENAI_API_KEY` is set. The upstream sees the masked prompt. No key keeps the stub, so the public demo and CI stay keyless. Upstream failure is HTTP 502 `model_backend_error`. See [ADR 0013](docs/adr/0013-openai-behind-allowed-chat.md).
- ML prompt-injection classifier (pure-Python TF-IDF + logistic regression) beside the regex heuristics. Deny when either gate fires; same `prompt_injection` rule. Held-out precision/recall asserted in CI. Opt out with `GATEWAY_INJECTION_ML=0`. See [ADR 0012](docs/adr/0012-ml-prompt-injection-classifier.md) and [docs/guardrails.md](docs/guardrails.md).
- OpenTelemetry `policy.decision` spans on every audit write, with `governance.rule` and related attributes (no raw prompt). JSON audit lines stay the compliance record. Console exporter on by default; optional OTLP via `OTEL_EXPORTER_OTLP_ENDPOINT`. See [ADR 0011](docs/adr/0011-opentelemetry-policy-spans.md) and [docs/opentelemetry.md](docs/opentelemetry.md).
- TypeScript admin console in `web/` (Next.js): approval queue, audit viewer, approved-model list, and policy playground. High-impact tools now need a signed `approval_token` from `POST /v1/admin/approvals/{id}/approve` instead of a declared `human_approved` flag ([ADR 0010](docs/adr/0010-signed-approval-tokens.md), [docs/admin-console.md](docs/admin-console.md)).
- Admin API under `/v1/admin/*` (header `X-Admin-Token`): pending approvals, recent audit ring, models, and `POST /v1/admin/explain` rule checklist. CORS origins via `GATEWAY_CORS_ORIGINS`.
- CI job `web`: OpenAPI typegen, typecheck, Vitest, and one Playwright smoke test.
- Public-demo abuse limits: 30 requests/minute per client (HTTP 429), 4000-character prompt cap, Container App max 1 replica with HTTP concurrency 10. Env: `GATEWAY_RATE_LIMIT_PER_MINUTE`, `GATEWAY_MAX_PROMPT_CHARS`. See [ADR 0009](docs/adr/0009-public-demo-abuse-limits.md).
- Destroy scripts for the Azure demo stack: `scripts/destroy-azure-demo.ps1` and `scripts/destroy-azure-demo.sh`.
- Public demo on Azure Container Apps: `infra/azure/demo/` deploys one Container App that scales to zero and pulls the image CI publishes to `ghcr.io` after tests pass on `main`. Container logs go to Log Analytics. See [ADR 0008](docs/adr/0008-azure-container-apps-demo.md) and [docs/azure-demo.md](docs/azure-demo.md).
- `.env.example` with the Azure `ARM_*` credentials Terraform needs for the demo deploy, plus the optional Hugging Face token (`HF_TOKEN`); `.env` stays gitignored. Docs note that Docker Spaces on free CPU currently need Hugging Face PRO; local Docker on port 7860 is the free demo path.
- Public demo path: `Dockerfile` serves the API on port 7860; `/` redirects to `/docs`. Ready allow and deny examples on `POST /v1/agent/act` and `POST /v1/a2a` (deny rule `target_agent_not_allowed`). README Try it section with a denied-request screenshot. See [ADR 0007](docs/adr/0007-huggingface-docker-demo.md) and [docs/hf-space.md](docs/hf-space.md).
- Cloth-shop LLM path: `multi-cloud-retail-agent` can set `LLM_PROVIDER=gateway` so every `generate()` is `POST /v1/chat`. The README shows the audit line (caller `cloth-shop-agent`, decision, prompt hash). See [ADR 0006](docs/adr/0006-retail-agent-via-chat.md).
- `test_cloth_shop_chat_audit_log` for that chat audit record.
- [docs/repo-guide.md](docs/repo-guide.md): a map of the folders, the path a call takes, and which files a change updates.
- Project rule that a change is unfinished until tests are updated and the ruff and pytest gate passes, and until the changelog, README, owning docs, and any architecture decision record match the change.
- [ADR 0005](docs/adr/0005-govern-a2a-with-agent-policy.md): A2A tasks use `check_agent_action`. A denial is `TASK_STATE_REJECTED` with the rule id.
- A2A JSON-RPC `SendMessage` on `POST /v1/a2a`. Agent cards at `GET /.well-known/agent-card.json` and `GET /v1/a2a/agents/{agent_id}/agent-card.json` (protocol binding `JSONRPC`, version `1.0`).
- Each A2A task runs `check_agent_action` (data class, lawful basis, region, human approval, peer allow-list) and then the existing model and prompt-injection checks.
- A passed task is `TASK_STATE_COMPLETED`. A failed check is `TASK_STATE_REJECTED` with the rule id on `result.task.metadata.rule`.
- Audit records for A2A tasks include `caller_agent`, `target_agent`, and the decision. The message text is stored as a SHA-256 hash.
- Example agents are the spice shop and the clothing store. `spice-invoice-agent` may compare supplier prices and cannot delete an invoice without a person. `cloth-shop-agent` may ask `cloth-catalog-agent` to draft a caption. The catalog agent cannot read spice invoices (`target_agent_not_allowed`), and `publish_catalog` needs human approval.
- `tests/test_a2a.py`, including `test_two_agents_one_allowed_one_blocked`.

### Changed

- `human_approved: true` alone no longer unlocks high-impact tools. A verified `approval_token` is required (A2A metadata field `approval_token` too).

### Fixed

- Public demo CORS: allow `https://*.vercel.app` (and the Production console URL by default) so the admin console is not blocked when Container App env vars are missing or a Preview URL is used. Startup logs the effective origin list.
- CI `web` job failed to install Python deps because it looked for `../requirements.txt` from the repo root; it now installs `requirements.txt` from `${{ github.workspace }}`.
- Audit records were dropped when the gateway ran under `uvicorn` or in a container, because the `audit` logger had no handler and Python discards `INFO` records by default. The logger now writes its JSON lines to stdout, where container log collectors such as Log Analytics pick them up.

## [0.2.0] - 2026-11-02

### Added

- `POST /v1/agent/act`. The gateway denies the call unless the agent is approved, the purpose is allowed, non-public data has a lawful basis, the data class and model region are allowed, the caller is named, the tool is allow-listed, code execution is off, high-impact tools have `human_approved`, the step is inside the budget, and the target agent is an allowed peer.
- Rules mapped to the GDPR, the EU AI Act, and the OWASP Agentic Top 10 2026, with a row in [docs/control-matrix.md](docs/control-matrix.md) for each denial reason.
- `config/agent_policy.yaml` and `tests/test_agent_policy.py`.

## [0.1.0] - 2026-10-31

### Added

- FastAPI gateway with `GET /health` and `POST /v1/chat`. Unapproved models are denied. Prompts are checked for injection and PII is masked before the stub model call.
- Approved-model registry (`config/approved_models.yaml`) with deny-by-default access by environment and data class.
- Audit log of caller, model, environment, data class, decision, and a SHA-256 of the prompt. Raw prompts are not stored.
- Architecture, Azure mapping, control matrix, threat model, model-onboarding checklist, and ADRs.
- Terraform skeleton for Azure and a CI workflow that runs ruff and pytest.
- MIT license.
