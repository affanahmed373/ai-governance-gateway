# ADR 0020: Private endpoints on the enterprise stack only

- Status: Accepted
- Date: 2026-12-02

## Context

The roadmap asks for private endpoints, Log Analytics, and Defender for Cloud. The public demo is a Container App with a public ingress and its own 30-day Log Analytics workspace. Putting private endpoints on that app would remove the URL visitors use. Defender for Cloud plans are subscription-wide and billed. CI must not turn them on.

`infra/azure/main.tf` already had a Log Analytics workspace, a Key Vault, and a Premium registry, with public network access left at the provider default.

## Decision

- Keep the public demo stack as it is: public ingress, no private endpoints.
- On the enterprise stack, disable public network access for Key Vault and the registry. Add a VNet, private DNS zones, and private endpoints for both.
- Leave the 90-day Log Analytics workspace in place.
- Write Defender for Cloud Standard plans for Key Vaults and Container Registry. `enable_defender` defaults to false, so an apply does not enable those paid plans.
- CI checks that the resources are in the file. CI does not run `terraform apply`.

## Consequences

+ The enterprise file matches the isolation the control matrix describes. Applying it is a separate, deliberate step.
+ Defender stays off until someone sets `enable_defender = true` and applies the stack.
+ The live demo URL is unchanged.
