import pytest

from omp_manager.models import AppConfig, ModelEntry, Provider
from omp_manager.yaml_codec import YamlConfigError, dump_yaml, load_yaml


def test_dump_and_load_use_omp_camel_case_fields():
    config = AppConfig(providers=[Provider(
        id="gateway",
        base_url="https://api.example.com/v1",
        api="openai-completions",
        api_key_ref="GATEWAY_API_KEY",
        auth_header=True,
        models=[ModelEntry(
            id="fast-model",
            name="Fast Model",
            context_window=128000,
            max_tokens=16384,
        )],
    )])

    text = dump_yaml(config)
    loaded = load_yaml(text)

    assert "baseUrl:" in text
    assert "contextWindow:" in text
    assert "maxTokens:" in text
    assert loaded == config


def test_keyless_provider_omits_api_key():
    config = AppConfig(providers=[Provider(
        id="local",
        base_url="http://127.0.0.1:1234/v1",
        auth="none",
        api_key_ref="SHOULD_NOT_BE_WRITTEN",
    )])

    text = dump_yaml(config)

    assert "auth: none" in text
    assert "apiKey:" not in text
    assert "SHOULD_NOT_BE_WRITTEN" not in text


def test_duplicate_yaml_mapping_key_is_rejected():
    with pytest.raises(YamlConfigError, match="duplicate key"):
        load_yaml(
            "providers:\n"
            "  gateway:\n"
            "    baseUrl: https://one.example/v1\n"
            "    baseUrl: https://two.example/v1\n"
        )


def test_load_yaml_supports_snake_case_keys():
    text = (
        "providers:\n"
        "  gateway:\n"
        "    base_url: https://api.example.com/v1\n"
        "    api_key: GATEWAY_KEY\n"
        "    auth_header: false\n"
        "    models:\n"
        "      - id: m1\n"
        "        context_window: 1000\n"
        "        max_tokens: 500\n"
    )
    loaded = load_yaml(text)
    provider = loaded.providers[0]
    assert provider.base_url == "https://api.example.com/v1"
    assert provider.api_key_ref == "GATEWAY_KEY"
    assert provider.auth_header is False
    assert provider.models[0].context_window == 1000
    assert provider.models[0].max_tokens == 500


def test_supports_reasoning_and_images_round_trip():
    config = AppConfig(providers=[Provider(
        id="gateway",
        base_url="https://api.example.com/v1",
        models=[
            ModelEntry(
                id="deepseek-r1",
                name="DeepSeek R1",
                supports_reasoning=True,
                supports_images=False,
            ),
            ModelEntry(
                id="claude-3-5-sonnet",
                name="Claude 3.5 Sonnet",
                supports_reasoning=False,
                supports_images=True,
            ),
        ],
    )])

    text = dump_yaml(config)
    assert "supportsReasoning: true" in text
    assert "supportsImages: true" in text

    loaded = load_yaml(text)
    assert loaded.providers[0].models[0].supports_reasoning is True
    assert loaded.providers[0].models[0].supports_images is False
    assert loaded.providers[0].models[1].supports_reasoning is False
    assert loaded.providers[0].models[1].supports_images is True


