# Admin console (how the pieces fit)

This note is for you coming back later. The console is the TypeScript showcase in `web/`. The gateway stays Python.

## Picture

```text
Browser (Vercel / localhost:3000)
   |
   |  NEXT_PUBLIC_GATEWAY_URL
   |  X-Admin-Token = GATEWAY_ADMIN_TOKEN
   v
FastAPI gateway (Azure Container Apps or uvicorn)
   |
   +-- POST /v1/agent/act     policy check; may enqueue pending approval
   +-- GET  /v1/admin/approvals
   +-- POST /v1/admin/approvals/{id}/approve  -> approval_token
   +-- GET  /v1/admin/audit
   +-- GET  /v1/admin/costs   token totals by caller after a real model call
   +-- GET  /v1/admin/models
   +-- POST /v1/admin/explain  every rule pass/fail for the playground
```

## Why a token, not a checkbox

`human_approved: true` was only a declaration. Anyone could send it. The console’s **Approve** button asks the gateway to mint a signed token (HMAC). The retry must send that token. The gateway checks agent, tool, purpose, caller, and expiry. Decision: [ADR 0010](adr/0010-signed-approval-tokens.md).

## Pages in `web/`

| Route | Job |
|---|---|
| `/` | Start here: 3-step guide (Deny → Approve → Audit) |
| `/playground` | Step 1. Pick a scenario (default: delete invoice), Run action |
| `/approvals` | Step 2. Approve + retry (mints token) or Reject |
| `/audit` | Step 3. Load recent deny/allow lines + model list |

### Demo path (what you click)

1. **Playground** → leave “Needs approval (delete invoice)” selected → **Run action** → see deny + “go to Approvals”.
2. **Approvals** → **Refresh** if empty → **Approve + retry**.
3. **Audit** → **Load** → deny then allow.

If Approvals shows `admin_token_required`, Vercel `NEXT_PUBLIC_ADMIN_TOKEN` must match Azure `gateway-admin-token` (often `dev-admin-token`), then redeploy Vercel.

## Local run

Terminal 1 — API:

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

Terminal 2 — console:

```powershell
cd web
copy .env.example .env.local
npm install
npm run gen:api
npm run dev
```

Open http://127.0.0.1:3000. Default admin token is `dev-admin-token` (same as the API default).

## Vercel

1. Import this GitHub repo in Vercel; set **Root Directory** to `web`.
2. Env: `NEXT_PUBLIC_GATEWAY_URL` = your Azure `/` base (no trailing path), `NEXT_PUBLIC_ADMIN_TOKEN` = a secret you also set on the Container App as `gateway-admin-token` (Azure secret names are lowercase + hyphens).
3. On the gateway, set `gateway-admin-token` / `gateway-approval-secret` to match Vercel. CORS allows any `https://*.vercel.app` host by default (Production + Preview); you can still narrow it with `gateway-cors-origins`.

Until CORS and the admin token match, the browser will show network or 401 errors.

## What is intentionally thin

- Pending approvals and the audit ring live in memory on one replica. Scale-to-zero clears them.
- There is no Entra login on the console yet; the admin token is the gate. The API can require an Entra Bearer token when `GATEWAY_ENTRA_TENANT_ID` and `GATEWAY_ENTRA_AUDIENCE` are set ([ADR 0014](adr/0014-optional-entra-access-tokens.md)). Leave those unset on the public demo.
- With no `OPENAI_API_KEY` on the API, chat and playground answers stay stubs. The console proves governance. A key on the gateway makes an allowed `/v1/chat` return the OpenAI text ([ADR 0013](adr/0013-openai-behind-allowed-chat.md)). Those calls add a row to `GET /v1/admin/costs`. The console has no cost page yet.
