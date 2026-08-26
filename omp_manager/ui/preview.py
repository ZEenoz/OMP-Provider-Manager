"""Pure helpers used by the Tkinter provider and preview views."""

from __future__ import annotations

from copy import deepcopy

from ..api_client import RemoteModel
from ..environment_store import is_valid_env_name
from ..models import AppConfig, ModelEntry
from ..yaml_codec import dump_yaml


def merge_remote_models(
    existing: list[ModelEntry],
    remote: list[RemoteModel],
) -> list[ModelEntry]:
    """Append new remote IDs while preserving all existing model metadata."""

    merged = deepcopy(existing)
    known_ids = {model.id for model in merged}
    for remote_model in remote:
        if not remote_model.id or remote_model.id in known_ids:
            continue
        merged.append(ModelEntry(
            id=remote_model.id,
            name=remote_model.name or remote_model.id,
            context_window=remote_model.context_window,
            max_tokens=remote_model.max_tokens,
            supports_reasoning=getattr(remote_model, "supports_reasoning", False),
            supports_images=getattr(remote_model, "supports_images", False),
        ))
        known_ids.add(remote_model.id)
    return merged


def preview_yaml(config: AppConfig) -> str:
    """Return safe YAML preview text with literal-looking key refs redacted."""

    preview_config = deepcopy(config)
    for provider in preview_config.providers:
        if not provider.id or not provider.id.strip():
            provider.id = "draft-provider"
        if (
            provider.auth == "apiKey"
            and provider.api_key_ref
            and not is_valid_env_name(provider.api_key_ref)
        ):
            provider.api_key_ref = "[redacted]"
    return dump_yaml(preview_config)
