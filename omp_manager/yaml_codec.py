"""Safe YAML conversion for OMP provider configuration."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import yaml

from .models import AppConfig, ModelEntry, Provider


class YamlConfigError(ValueError):
    """Raised when the YAML cannot be safely mapped to the config model."""


class _UniqueKeyLoader(yaml.SafeLoader):
    """Safe loader that rejects duplicate mapping keys instead of overwriting."""


def _construct_unique_mapping(loader: _UniqueKeyLoader, node: yaml.MappingNode, deep: bool = False):
    mapping: dict[Any, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise YamlConfigError(f"duplicate key: {key}")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


_UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_unique_mapping,
)


def load_yaml(text: str) -> AppConfig:
    """Parse safe YAML text into the domain model."""

    try:
        raw = yaml.load(text, Loader=_UniqueKeyLoader)
    except YamlConfigError:
        raise
    except yaml.YAMLError as exc:
        problem = getattr(exc, "problem", None) or str(exc)
        raise YamlConfigError(f"invalid YAML: {problem}") from exc

    if raw is None:
        return AppConfig()
    if not isinstance(raw, Mapping):
        raise YamlConfigError("root must be a mapping")

    unknown_root_keys = set(raw) - {"providers"}
    if unknown_root_keys:
        keys = ", ".join(sorted(str(key) for key in unknown_root_keys))
        raise YamlConfigError(f"unsupported root key: {keys}")

    providers_raw = raw.get("providers", {})
    if providers_raw is None:
        providers_raw = {}
    if not isinstance(providers_raw, Mapping):
        raise YamlConfigError("providers must be a mapping")

    providers: list[Provider] = []
    for provider_id, provider_raw in providers_raw.items():
        if not isinstance(provider_raw, Mapping):
            raise YamlConfigError(f"provider {provider_id!r} must be a mapping")
        provider_data = dict(provider_raw)
        models_raw = provider_data.pop("models", [])
        if models_raw is None:
            models_raw = []
        if not isinstance(models_raw, list):
            raise YamlConfigError(f"provider {provider_id!r}.models must be a list")

        models = [
            _model_from_mapping(provider_id, index, model_raw)
            for index, model_raw in enumerate(models_raw)
        ]
        base_url = provider_data.pop("baseUrl", provider_data.pop("base_url", ""))
        api = provider_data.pop("api", "openai-completions")
        auth = provider_data.pop("auth", "apiKey")
        api_key_ref = provider_data.pop("apiKey", provider_data.pop("api_key", None))
        auth_header = provider_data.pop("authHeader", provider_data.pop("auth_header", True))
        providers.append(Provider(
            id=provider_id,
            base_url=base_url,
            api=api,
            auth=auth,
            api_key_ref=api_key_ref,
            auth_header=auth_header,
            models=models,
            extra=provider_data,
        ))

    return AppConfig(providers=providers)


def _model_from_mapping(provider_id: Any, index: int, model_raw: Any) -> ModelEntry:
    if not isinstance(model_raw, Mapping):
        raise YamlConfigError(
            f"provider {provider_id!r}.models[{index}] must be a mapping"
        )
    model_data = dict(model_raw)
    context_window = model_data.pop("contextWindow", model_data.pop("context_window", None))
    max_tokens = model_data.pop("maxTokens", model_data.pop("max_tokens", None))
    supports_reasoning = bool(
        model_data.pop("supportsReasoning", model_data.pop("reasoning", model_data.pop("supports_reasoning", False)))
    )
    supports_images = bool(
        model_data.pop("supportsImages", model_data.pop("supportsImage", model_data.pop("image", model_data.pop("supports_images", False))))
    )
    return ModelEntry(
        id=model_data.pop("id", ""),
        name=model_data.pop("name", ""),
        context_window=context_window,
        max_tokens=max_tokens,
        supports_reasoning=supports_reasoning,
        supports_images=supports_images,
        extra=model_data,
    )


def dump_yaml(config: AppConfig) -> str:
    """Serialize a domain config using OMP's field names and safe YAML."""

    providers: dict[str, dict[str, Any]] = {}
    for provider in config.providers:
        provider_data: dict[str, Any] = {
            **provider.extra,
            "baseUrl": provider.base_url,
            "api": provider.api,
            "auth": provider.auth,
            "models": [_model_to_mapping(model) for model in provider.models],
        }
        if provider.auth == "apiKey" and provider.api_key_ref:
            provider_data["apiKey"] = provider.api_key_ref
            provider_data["authHeader"] = provider.auth_header
        else:
            provider_data.pop("apiKey", None)
            provider_data.pop("authHeader", None)
        providers[provider.id] = provider_data

    return yaml.safe_dump(
        {"providers": providers},
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
    )


def _model_to_mapping(model: ModelEntry) -> dict[str, Any]:
    model_data: dict[str, Any] = {
        **model.extra,
        "id": model.id,
    }
    if model.name:
        model_data["name"] = model.name
    if model.context_window is not None:
        model_data["contextWindow"] = model.context_window
    if model.max_tokens is not None:
        model_data["maxTokens"] = model.max_tokens
    if model.supports_reasoning:
        model_data["supportsReasoning"] = True
    if model.supports_images:
        model_data["supportsImages"] = True
    return model_data
