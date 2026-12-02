# Roadmap

Planned improvements. Each item lists the skill it proves and what "done" means.
Add the skill to the CV only after the item is pushed.

## Frontend showcase and hosting
- Frontend: **TypeScript showcase.** Next.js (TypeScript) admin console in `web/` (section 2c). The FastAPI gateway stays Python; the console reads TypeScript types generated from its OpenAPI schema.
- Demo hosting: console on Vercel (Hobby plan, free for personal projects); API on Azure Container Apps with scale to zero (section 2b, ADR 0008). Hugging Face Docker Spaces now need PRO.
- Cloud: Azure Container Apps on the consumption plan with minimum replicas 0, as in ADR 0003, so nothing is billed while idle.

## 1. Govern A2A calls (priority: medium)
Proves: A2A protocol in public code.
- [x] Accept A2A agent-to-agent requests (agent card + task messages) on a new endpoint.
- [x] Apply the existing `check_agent_action` rules (data class, lawful basis, region, human approval) to each A2A task.
- [x] Audit-log caller agent, target agent and decision.
Done when: a demo with two small agents shows one A2A call allowed and one blocked.

## 2. Use it in front of a real agent (priority: high)
Proves: the gateway works on real traffic, not just tests.
- [x] Route `multi-cloud-retail-agent` LLM calls through the gateway (`/chat`) and show the audit log in the README.

## 2b. Live demo (priority: high)
Proves: the policy engine can be tried, not only read.
- [x] Add a `Dockerfile` (port 7860); no LLM key needed for the policy checks.
- [x] Deploy it publicly: Azure Container Apps, scale to zero, image from `ghcr.io` ([docs/azure-demo.md](docs/azure-demo.md)); abuse limits and destroy scripts ([ADR 0009](docs/adr/0009-public-demo-abuse-limits.md)).
- [x] Open on the FastAPI `/docs` page with two ready example requests: one action allowed, one denied with the rule id from the control matrix.
- [x] "Try it" link and a screenshot of a denied request at the top of the README.
Done when: a visitor sees an allow and a deny within one minute (local `/docs` or the Space after publish).

## 2c. TypeScript admin console (priority: high)
Proves: TypeScript (Next.js) in public code, and a human approval step that is enforced, not declared.
- [x] Next.js App Router + TypeScript in `web/`; API types generated from the FastAPI OpenAPI schema (`openapi-typescript`).
- [x] Approval queue: a reviewer approves or rejects a pending high-impact action; approval issues a signed token that `POST /v1/agent/act` verifies.
- [x] Audit log viewer with filters (caller, agent, rule id, decision), approved-model list, and a playground that runs an action and shows each rule's allow or deny.
- [x] Vitest unit tests, one Playwright test, and a CI job for type-check, lint and tests.
- [x] Deploy to Vercel; API base URL from an environment variable; CORS on the API allows only the Vercel domain ([docs/admin-console.md](docs/admin-console.md)). Live console: https://ai-governance-gateway-psi.vercel.app
Done when: on the Vercel link, an action is denied, a reviewer approves it in the queue, and the retried action passes.

## 3. OpenTelemetry audit trail (priority: medium)
Proves: OpenTelemetry, enterprise observability.
- [x] Emit each policy decision as an OpenTelemetry span with the rule id from the control matrix.
- [x] Keep the JSON audit log as the compliance record.
Done when: a denied action produces a `policy.decision` span whose `governance.rule` matches the JSON audit rule id ([docs/opentelemetry.md](docs/opentelemetry.md)).

## 4. Stronger guardrails (priority: low)
Proves: classical ML next to heuristics, with measured precision/recall.
- [x] Add an ML-based prompt-injection classifier next to the pattern rules and report precision/recall on a small labelled set.
Done when: a paraphrase the regex misses is denied, and CI asserts precision and recall on the held-out labels ([ADR 0012](docs/adr/0012-ml-prompt-injection-classifier.md), [docs/guardrails.md](docs/guardrails.md)).

## 5. Real answer on `/v1/chat` (priority: high)
Proves: the cloth shop can get a model answer through the same policy pipeline.
- [x] After an allow, call OpenAI `gpt-4o-mini` for registry id `gpt-4o-mini-eu` when `OPENAI_API_KEY` is set. Send the masked prompt. Keep the stub when the key is absent.
Done when: an allowed chat returns the model text, a deny never calls OpenAI, and CI passes with no key ([ADR 0013](docs/adr/0013-openai-behind-allowed-chat.md)).

## 6. Entra ID on the API (priority: high)
Proves: JWT validation and role mapping, without breaking the public demo.
- [x] When tenant id and audience are set, require an RS256 Bearer token on chat, agent, and A2A. Map `Gateway.Caller` and `Gateway.Admin`. Take `caller` from the token.
- [x] Leave the check off by default so the demo and the console's `X-Admin-Token` keep working.
Done when: a token's `preferred_username` is the audit caller, a token with no role is HTTP 403, and the suite still passes with the variables unset ([ADR 0014](docs/adr/0014-optional-entra-access-tokens.md)).

## 7. Langfuse and cost (priority: medium)
Proves: traces and a per-team cost figure beside the compliance log.
- [x] After a real OpenAI call, total tokens by audit caller and price them at the gpt-4o-mini list price. Expose `GET /v1/admin/costs`.
- [x] When Langfuse keys are set, post a generation with those totals and no prompt. Leave the JSON audit line and the `policy.decision` span in place.
Done when: two callers show separate totals, a denied call adds nothing, and the Langfuse body has no prompt text ([ADR 0015](docs/adr/0015-langfuse-beside-audit.md)).

## 8. Red-team list in CI (priority: medium)
Proves: injection and data-leakage cases fail the build when the gate regresses.
- [x] Deny every listed injection on `POST /v1/chat` before any model call, and check the same deny on one agent action and one A2A task.
- [x] Mask email, phone, and IBAN on an allowed chat. Keep those values out of the audit line.
- [x] Run `tests/test_redteam.py` as its own CI step. One ordinary shop question must still be allowed.
Done when: CI fails if a listed attack is allowed or if raw personal data reaches the model ([ADR 0016](docs/adr/0016-red-team-cases-in-ci.md)).

## 9. Mask the model answer (priority: medium)
Proves: personal data echoed by the model does not leave the gateway.
- [x] Replace email, phone, and IBAN in the text returned by `POST /v1/chat` and `POST /v1/agent/act`.
- [x] Apply the same replacement to an allowed A2A artifact.
- [x] Fail CI if a mocked completion that contains those values is returned in the clear.
Done when: the caller sees `[EMAIL]`, `[PHONE]`, and `[IBAN]` instead of the raw values ([ADR 0017](docs/adr/0017-mask-model-output.md)).

## 10. Azure OpenAI region pin (priority: medium)
Proves: the `westeurope` label can be a real Azure deployment, without taking the public OpenAI path away from the shop.
- [x] When `AZURE_OPENAI_API_KEY` is set, send an allowed `gpt-4o-mini-eu` call to the Azure deployment.
- [x] Require `AZURE_OPENAI_REGION` to match the registry region. A mismatch calls neither Azure nor public OpenAI.
- [x] Leave the Azure variables unset and keep the stub, or use `OPENAI_API_KEY` alone for the shop path.
Done when: a matching region returns `backend: azure-openai`, and `eastus` is HTTP 502 with no upstream call ([ADR 0018](docs/adr/0018-azure-openai-region-pin.md)).

## 11. Arithmetic sandbox (priority: medium)
Proves: `run_code` cannot execute arbitrary code, and a safe expression still needs a person.
- [x] Deny names, calls, strings, and `**`.
- [x] After a signed approval token, evaluate `(2 + 2) * 3` in-process and skip the model.
Done when: the HTTP response is `12` with `backend: sandbox`, and `__import__('os')` is still `code_execution_denied` ([ADR 0019](docs/adr/0019-arithmetic-code-sandbox.md)).

## 12. Private enterprise stack (priority: medium)
Proves: Key Vault and the registry can leave the public internet without taking the demo URL down.
- [x] Private endpoints and private DNS for Key Vault and the container registry. Public network access off on those two.
- [x] Keep the 90-day Log Analytics workspace.
- [x] Defender for Cloud plans for Key Vaults and Container Registry, default off.
- [x] Leave `infra/azure/demo` on a public ingress.
Done when: CI reads those resources from the enterprise file and the demo file has no private endpoint ([ADR 0020](docs/adr/0020-private-enterprise-stack.md)).
