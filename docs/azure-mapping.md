# Azure Mapping

How each platform capability maps to Azure services. This is a design reference; adapt it to your tenant and policies.

| Capability | Azure service | Notes |
|---|---|---|
| Identity and SSO | Microsoft Entra ID | App registrations, app roles, group-based access |
| Workload identity | Managed Identity | No stored credentials for service-to-service calls |
| Secrets and keys | Azure Key Vault | Rotation policy, RBAC, soft-delete and purge protection |
| Model hosting | Azure OpenAI / Azure AI Foundry | Pin region and deployment; use content filters |
| Content safety | Azure AI Content Safety | Input/output filtering, prompt shields |
| Gateway runtime | Azure Container Apps | Autoscale, revisions for safe rollout |
| Image registry | Azure Container Registry | Scan images, restrict pull via managed identity |
| API front door | Azure API Management | Auth, quotas, rate limits, usage per product/team |
| Network isolation | VNet + Private Endpoints | Enterprise stack: Key Vault and the registry. The public demo stays on a public ingress ([ADR 0020](adr/0020-private-enterprise-stack.md)) |
| Storage | Azure Blob Storage | Documents/artifacts; encryption and lifecycle rules |
| Logging and audit | Azure Monitor + Log Analytics | Enterprise workspace retains 90 days. The public demo has its own 30-day workspace |
| Security posture | Microsoft Defender for Cloud | Plans for Key Vault and Container Registry are in the enterprise stack and off unless `enable_defender` is true |
| Policy enforcement | Azure Policy | Region restrictions, required tags, deny public access |
| Data governance | Microsoft Purview | Classification and lineage |
| IaC | Terraform | Reviewed via PR; state in a secured backend |
| CI/CD | GitHub Actions / GitLab CI | Test and security gates before deploy |

## Environment separation

Use separate subscriptions or at minimum separate resource groups and identities for Dev, UAT and Prod. No shared keys across environments.

## Least privilege example

The gateway's managed identity gets only: `Cognitive Services OpenAI User` on the model resource, `Key Vault Secrets User` on its vault, and write access to the log workspace.
