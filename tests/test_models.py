from omp_manager.models import AppConfig, ModelEntry, Provider


def test_model_and_provider_defaults_are_safe():
    provider = Provider(id="local", base_url="http://127.0.0.1:1234/v1")

    assert provider.api == "openai-completions"
    assert provider.auth == "apiKey"
    assert provider.api_key_ref is None
    assert provider.models == []
    assert ModelEntry(id="model").context_window is None
    assert AppConfig().providers == []
