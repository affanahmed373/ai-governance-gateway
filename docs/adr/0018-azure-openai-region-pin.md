# ADR 0018: Azure OpenAI when the region must be true

- Status: Accepted
- Date: 2026-12-02

## Context

Registry id `gpt-4o-mini-eu` is labeled `westeurope`. [ADR 0013](0013-openai-behind-allowed-chat.md) sends that id to `api.openai.com` when `OPENAI_API_KEY` is set. Public OpenAI does not pin that region. The cloth shop uses that public path and does not run Azure OpenAI. The residency control still needs a client that can.

Azure OpenAI is a different host, key, and deployment name. Turning the registry provider over to Azure would make the shop stub out whenever the Azure key is absent, including the local OpenAI test.

## Decision

- `gpt-4o-mini-eu` stays `provider: openai`. The shop path is unchanged.
- When `AZURE_OPENAI_API_KEY` is set, an allowed call for that provider goes to Azure OpenAI and does not fall through to `api.openai.com`.
- `AZURE_OPENAI_REGION` must equal the registry region, and that region must be `westeurope`, `northeurope`, or `on-prem`. A mismatch is HTTP 502 `model_backend_error` and no upstream call.
- The endpoint must be an `https` origin. The deployment name is `AZURE_OPENAI_DEPLOYMENT`. The default API version is `2024-10-21`.
- With the Azure key unset, `OPENAI_API_KEY` still calls public OpenAI. With neither key, the answer stays the stub. The public demo sets neither.
- Token totals include an Azure call the same way they include a public OpenAI call. The answer is still masked.

## Consequences

+ An operator who creates the Azure resource in `westeurope` and sets the four variables gets a region-pinned answer for the same registry id.
+ The gateway checks the declared region. It does not ask Azure which region the resource was created in.
+ A set Azure key with a wrong region fails the call. It does not quietly bill public OpenAI.
+ Leave the Azure variables unset on the public Container App.
