"""The enterprise Terraform skeleton keeps private endpoints and Defender in source.

CI does not apply it. The public demo stack stays reachable without these resources.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENTERPRISE = (ROOT / "infra" / "azure" / "main.tf").read_text(encoding="utf-8")
VARIABLES = (ROOT / "infra" / "azure" / "variables.tf").read_text(encoding="utf-8")
DEMO = (ROOT / "infra" / "azure" / "demo" / "main.tf").read_text(encoding="utf-8")


def test_enterprise_stack_has_private_endpoints_logs_and_defender():
    assert 'resource "azurerm_log_analytics_workspace"' in ENTERPRISE
    assert 'resource "azurerm_private_endpoint" "key_vault"' in ENTERPRISE
    assert 'resource "azurerm_private_endpoint" "registry"' in ENTERPRISE
    assert "privatelink.vaultcore.azure.net" in ENTERPRISE
    assert "privatelink.azurecr.io" in ENTERPRISE
    assert "public_network_access_enabled = false" in ENTERPRISE
    assert 'resource "azurerm_security_center_subscription_pricing" "key_vaults"' in ENTERPRISE
    assert 'resource "azurerm_security_center_subscription_pricing" "container_registry"' in ENTERPRISE
    assert "enable_defender" in ENTERPRISE
    assert "default     = false" in VARIABLES


def test_public_demo_stack_stays_on_a_public_ingress():
    assert 'resource "azurerm_log_analytics_workspace"' in DEMO
    assert "azurerm_private_endpoint" not in DEMO
    assert "external_enabled = true" in DEMO
