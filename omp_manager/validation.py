"""Validation rules for OMP provider configuration."""

from __future__ import annotations

import re
from urllib.parse import urlparse

from .constants import AUTH_MODES, SUPPORTED_APIS
from .models import AppConfig, ValidationIssue


_PROVIDER_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
_ENV_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def validate_config(config: AppConfig) -> list[ValidationIssue]:
    """Return structured errors and warnings for an application config."""

    issues: list[ValidationIssue] = []
    provider_ids: set[str] = set()

    if not isinstance(config.providers, list):
        return [ValidationIssue("error", "providers", "Providers must be a list")]

    for provider_index, provider in enumerate(config.providers):
        provider_path = f"providers[{provider_index}]"
        provider_id = getattr(provider, "id", None)
        if not isinstance(provider_id, str) or not provider_id.strip():
            issues.append(ValidationIssue(
                "error",
                f"{provider_path}.id",
                "Provider ID is required",
            ))
        elif _PROVIDER_ID_RE.fullmatch(provider_id) is None:
            issues.append(ValidationIssue(
                "error",
                f"{provider_path}.id",
                "Use letters, numbers, dots, underscores, or hyphens",
            ))
        elif provider_id in provider_ids:
            issues.append(ValidationIssue(
                "error",
                f"{provider_path}.id",
                "Provider ID is duplicated",
            ))
        else:
            provider_ids.add(provider_id)

        _validate_base_url(issues, provider_path, getattr(provider, "base_url", None))
        _validate_api(issues, provider_path, getattr(provider, "api", None))

        auth = getattr(provider, "auth", None)
        if auth not in AUTH_MODES:
            issues.append(ValidationIssue(
                "error",
                f"{provider_path}.auth",
                f"Auth must be one of: {', '.join(AUTH_MODES)}",
            ))
        elif auth == "apiKey":
            api_key_ref = getattr(provider, "api_key_ref", None)
            if not isinstance(api_key_ref, str) or not api_key_ref.strip():
                issues.append(ValidationIssue(
                    "error",
                    f"{provider_path}.apiKey",
                    "API-key environment-variable reference is required",
                ))
            elif _ENV_NAME_RE.fullmatch(api_key_ref.strip()) is None:
                issues.append(ValidationIssue(
                    "warning",
                    f"{provider_path}.apiKey",
                    "This value is not a conventional environment-variable name; OMP may treat it as a literal",
                ))

        if not isinstance(getattr(provider, "auth_header", None), bool):
            issues.append(ValidationIssue(
                "error",
                f"{provider_path}.authHeader",
                "Bearer-header setting must be true or false",
            ))

        _validate_models(issues, provider_path, getattr(provider, "models", None))

    return issues


def has_errors(issues: list[ValidationIssue]) -> bool:
    """Return whether any issue blocks saving."""

    return any(issue.level == "error" for issue in issues)


def _validate_base_url(
    issues: list[ValidationIssue],
    provider_path: str,
    base_url: object,
) -> None:
    if not isinstance(base_url, str) or not base_url.strip():
        issues.append(ValidationIssue(
            "error",
            f"{provider_path}.baseUrl",
            "Base URL is required",
        ))
        return
    parsed = urlparse(base_url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        issues.append(ValidationIssue(
            "error",
            f"{provider_path}.baseUrl",
            "Base URL must be an http or https URL with a host",
        ))


def _validate_api(
    issues: list[ValidationIssue],
    provider_path: str,
    api: object,
) -> None:
    if api not in SUPPORTED_APIS:
        issues.append(ValidationIssue(
            "error",
            f"{provider_path}.api",
            f"API protocol must be one of: {', '.join(SUPPORTED_APIS)}",
        ))


def _validate_models(
    issues: list[ValidationIssue],
    provider_path: str,
    models: object,
) -> None:
    if not isinstance(models, list):
        issues.append(ValidationIssue(
            "error",
            f"{provider_path}.models",
            "Models must be a list",
        ))
        return

    seen_model_ids: set[str] = set()
    for model_index, model in enumerate(models):
        model_path = f"{provider_path}.models[{model_index}]"
        model_id = getattr(model, "id", None)
        if not isinstance(model_id, str) or not model_id.strip():
            issues.append(ValidationIssue(
                "error",
                f"{model_path}.id",
                "Model ID is required",
            ))
        elif model_id in seen_model_ids:
            issues.append(ValidationIssue(
                "error",
                f"{model_path}.id",
                "Model ID is duplicated within this provider",
            ))
        else:
            seen_model_ids.add(model_id)

        for field_name, attribute_name in (
            ("contextWindow", "context_window"),
            ("maxTokens", "max_tokens"),
        ):
            value = getattr(model, attribute_name, None)
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value <= 0
            ):
                issues.append(ValidationIssue(
                    "error",
                    f"{model_path}.{field_name}",
                    f"{field_name} must be a positive integer",
                ))
