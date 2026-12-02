# ADR 0014: Optional Entra access tokens

- Status: Accepted
- Date: 2026-12-02

## Context

The architecture says the caller presents an Entra ID token and the gateway reads the identity from it. Today `caller` is a JSON field, so any client can claim `team-a`, and `/v1/admin/*` trusts a shared `X-Admin-Token`. The public demo and the Vercel console have no Entra app registration. Requiring a token on every request would break both.

PyJWT plus `cryptography` is the usual verifier. That native wheel is blocked by Application Control on the machine this repo is developed on, the same constraint that kept the injection classifier pure Python.

## Decision

- Entra checks stay off until `GATEWAY_ENTRA_TENANT_ID` and `GATEWAY_ENTRA_AUDIENCE` are both set (hyphenated Azure names work too).
- When on, `POST /v1/chat`, `POST /v1/agent/act`, and `POST /v1/a2a` require `Authorization: Bearer`. The token must be RS256, from issuer `https://login.microsoftonline.com/{tenant}/v2.0`, for that audience, and unexpired. The audit `caller` becomes `preferred_username`, then `upn`, then `oid`. The JSON `caller` is ignored.
- App role `Gateway.Caller` or `Gateway.Admin` may call those routes. Anything else is HTTP 403 `role_not_allowed`. Missing or bad tokens are HTTP 401.
- Admin routes accept a Bearer token with `Gateway.Admin`. With no Bearer header they still accept `X-Admin-Token`, so the console keeps working.
- Signature check uses the pure-Python `rsa` package. Keys come from the tenant JWKS, cached for 10 minutes. `GATEWAY_ENTRA_JWK` pins one public JWK for tests.

## Consequences

+ The public demo and CI stay anonymous-caller demos. A real tenant turns the check on without a second code path to maintain.
+ A client can no longer put someone else's name in `caller` once Entra is on.
- The console does not perform an Entra login. It still sends the shared admin token.
- `api.openai.com` and the shops are unchanged. This only applies to calls that hit this gateway.
- JWKS fetch failure is HTTP 503 `entra_jwks_unavailable`. The static JWK is for tests, not the Container App.
