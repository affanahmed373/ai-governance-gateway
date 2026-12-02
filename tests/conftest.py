import pytest

from app.rate_limit import limiter


@pytest.fixture(autouse=True)
def _demo_limits_for_tests(monkeypatch):
    """Keep the suite under the public rate budget unless a test sets its own."""
    monkeypatch.setenv("GATEWAY_RATE_LIMIT_PER_MINUTE", "0")
    monkeypatch.setenv("GATEWAY_MAX_PROMPT_CHARS", "4000")
    monkeypatch.setenv("OTEL_CONSOLE_EXPORTER", "0")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    for name in (
        "AZURE_OPENAI_API_KEY",
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_OPENAI_DEPLOYMENT",
        "AZURE_OPENAI_REGION",
        "AZURE_OPENAI_API_VERSION",
        "azure-openai-api-key",
        "azure-openai-endpoint",
        "azure-openai-deployment",
        "azure-openai-region",
        "azure-openai-api-version",
    ):
        monkeypatch.delenv(name, raising=False)
    for name in (
        "GATEWAY_ENTRA_TENANT_ID",
        "GATEWAY_ENTRA_AUDIENCE",
        "GATEWAY_ENTRA_JWK",
        "gateway-entra-tenant-id",
        "gateway-entra-audience",
        "gateway-entra-jwk",
        "LANGFUSE_PUBLIC_KEY",
        "LANGFUSE_SECRET_KEY",
        "LANGFUSE_HOST",
        "langfuse-public-key",
        "langfuse-secret-key",
        "langfuse-host",
    ):
        monkeypatch.delenv(name, raising=False)
    from app.cost import cost_store

    cost_store.clear()
    limiter.reset()
    yield
    limiter.reset()
