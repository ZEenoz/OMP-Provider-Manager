"""Domain models for OMP provider configuration."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ModelEntry:
    """One explicit model entry under an OMP provider."""

    id: str
    name: str = ""
    context_window: int | None = None
    max_tokens: int | None = None
    supports_reasoning: bool = False
    supports_images: bool = False
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class Provider:
    """One custom OMP provider keyed by its canonical provider ID."""

    id: str
    base_url: str = ""
    api: str = "openai-completions"
    auth: str = "apiKey"
    api_key_ref: str | None = None
    auth_header: bool = True
    models: list[ModelEntry] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class AppConfig:
    """Complete contents of an OMP models.yml file."""

    providers: list[Provider] = field(default_factory=list)


@dataclass(frozen=True)
class ValidationIssue:
    """One user-facing configuration validation result."""

    level: str
    path: str
    message: str
