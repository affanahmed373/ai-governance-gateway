# ADR 0017: Mask personal data in the model answer

- Status: Accepted
- Date: 2026-12-02

## Context

Input masking stops an email, phone, or IBAN from being sent to the model. The model can still write those values in its answer. Chat, agent actions, and A2A tasks returned that text unchanged. The control matrix already called this an output filter. Azure AI Content Safety would do a broader scan. It needs its own key and a network call, so CI could not run it.

## Decision

- After the model returns, run the same email, phone, and IBAN replacement on the answer before the caller sees it.
- `/v1/chat` and `/v1/agent/act` share that step. An allowed A2A task masks the artifact text the same way.
- The audit line stays a hash of the prompt. It does not gain the answer.
- Token totals still count the upstream usage. Masking does not change the bill.

## Consequences

+ A completion that echoes an email, phone, or IBAN does not leave the gateway in the clear. CI fails if that regresses.
+ The patterns are the same demo-grade expressions as the input mask. A novel identifier can still pass.
+ The upstream has already generated the text. This filter protects the caller and the response body, not the provider's logs.
