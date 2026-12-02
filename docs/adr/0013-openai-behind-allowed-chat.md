# ADR 0013: OpenAI behind an allowed chat call

- Status: Accepted
- Date: 2026-12-01

## Context

`multi-cloud-retail-agent` already answers with OpenAI, DeepSeek, Gemini, Vertex, and Bedrock. It does not call Azure OpenAI. When `LLM_PROVIDER=gateway`, every `generate()` is `POST /v1/chat` with registry id `gpt-4o-mini-eu`, and this process returned `[stub] would call gpt-4o-mini-eu`.

Azure OpenAI would pin the call to `westeurope`. That is still the residency path in the README. It is a new deployment the shop does not use. The shop's working model is OpenAI `gpt-4o-mini`.

## Decision

- After model policy, prompt-injection, and PII masking allow the request, call OpenAI chat completions when the registry `provider` is `openai` and `OPENAI_API_KEY` is set.
- `gpt-4o-mini-eu` stays the governance id. `upstream_model` is `gpt-4o-mini`. The HTTP body is the masked prompt, not the raw text.
- The same helper serves `/v1/chat`, `/v1/agent/act`, and an allowed A2A task. A denied check never calls OpenAI.
- With no key, keep the stub. The public demo and CI stay keyless.
- An upstream HTTP or network failure is HTTP 502 `model_backend_error`. The audit line for `/v1/chat` and `/v1/agent/act` is already `allowed`, because the policy decision passed.

## Consequences

+ `LLM_PROVIDER=gateway` can return a real shop answer using a provider that repo already runs.
+ Denies, the public demo, and CI do not spend model tokens.
- `api.openai.com` does not pin the registry region `westeurope`. Agent region checks still read that label. Azure OpenAI makes the region true when its key is set ([ADR 0018](0018-azure-openai-region-pin.md)).
- A key on the Container App would bill OpenAI for allowed demo traffic. Leave it unset on the public demo.
