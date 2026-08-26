from omp_manager.models import AppConfig, ModelEntry, Provider
from omp_manager.validation import has_errors, validate_config


def test_valid_keyless_provider_has_no_errors():
    issues = validate_config(AppConfig(providers=[Provider(
        id="local-proxy",
        base_url="http://127.0.0.1:4000/v1",
        auth="none",
        models=[ModelEntry(id="local-model")],
    )]))

    assert issues == []
    assert has_errors(issues) is False


def test_invalid_provider_and_duplicate_model_are_reported():
    issues = validate_config(AppConfig(providers=[Provider(
        id="bad id",
        base_url="not-a-url",
        api="unsupported-api",
        auth="apiKey",
        models=[ModelEntry(id="same"), ModelEntry(id="same")],
    )]))

    paths = {issue.path for issue in issues if issue.level == "error"}
    assert "providers[0].id" in paths
    assert "providers[0].baseUrl" in paths
    assert "providers[0].api" in paths
    assert "providers[0].apiKey" in paths
    assert "providers[0].models[1].id" in paths
    assert has_errors(issues) is True


def test_literal_api_key_reference_is_only_a_warning():
    issues = validate_config(AppConfig(providers=[Provider(
        id="gateway",
        base_url="https://api.example.com/v1",
        api_key_ref="literal-secret-value",
        models=[ModelEntry(id="model")],
    )]))

    assert any(issue.level == "warning" for issue in issues)
    assert has_errors(issues) is False


def test_optional_model_limits_must_be_positive_integers():
    issues = validate_config(AppConfig(providers=[Provider(
        id="gateway",
        base_url="https://api.example.com/v1",
        api_key_ref="GATEWAY_API_KEY",
        models=[ModelEntry(id="model", context_window=0, max_tokens=-1)],
    )]))

    paths = {issue.path for issue in issues if issue.level == "error"}
    assert "providers[0].models[0].contextWindow" in paths
    assert "providers[0].models[0].maxTokens" in paths
