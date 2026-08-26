"""Filesystem persistence for OMP provider configuration."""

from __future__ import annotations

import os
import shutil
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable

from .models import AppConfig
from .validation import has_errors, validate_config
from .yaml_codec import YamlConfigError, dump_yaml, load_yaml


class ConfigStoreError(RuntimeError):
    """Base error for configuration file operations."""


class ConfigLoadError(ConfigStoreError):
    """Raised when the existing configuration cannot be read or parsed."""


class ConfigValidationError(ConfigStoreError):
    """Raised when a configuration cannot be saved due to validation errors."""


@dataclass(frozen=True)
class SaveResult:
    """Details about a successful configuration save."""

    path: Path
    backup_path: Path | None
    bytes_written: int


def default_config_path() -> Path:
    """Return the default per-user OMP models file path."""

    return Path.home() / ".omp" / "agent" / "models.yml"


class ConfigStore:
    """Load and safely persist an OMP models.yml file."""

    def __init__(
        self,
        path: Path,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.path = Path(path)
        self._clock = clock or datetime.now

    def load(self) -> AppConfig:
        """Load the target file, returning an empty config when absent."""

        if not self.path.exists():
            return AppConfig()
        try:
            text = self.path.read_text(encoding="utf-8")
        except OSError as exc:
            raise ConfigLoadError(f"could not read {self.path}: {exc}") from exc
        try:
            return load_yaml(text)
        except YamlConfigError as exc:
            raise ConfigLoadError(str(exc)) from exc

    def save(self, config: AppConfig) -> SaveResult:
        """Validate and atomically replace the target, preserving a backup."""

        issues = validate_config(config)
        errors = [issue for issue in issues if issue.level == "error"]
        if has_errors(issues):
            details = "; ".join(f"{issue.path}: {issue.message}" for issue in errors)
            raise ConfigValidationError(f"validation failed: {details}")

        text = dump_yaml(config)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        backup_path = self._create_backup()
        temp_path: Path | None = None
        try:
            file_descriptor, temp_name = tempfile.mkstemp(
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                dir=self.path.parent,
            )
            temp_path = Path(temp_name)
            with os.fdopen(file_descriptor, "w", encoding="utf-8", newline="\n") as stream:
                stream.write(text)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_path, self.path)
            temp_path = None
        except OSError as exc:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass
            raise ConfigStoreError(f"could not save {self.path}: {exc}") from exc

        return SaveResult(
            path=self.path,
            backup_path=backup_path,
            bytes_written=len(text.encode("utf-8")),
        )

    def _create_backup(self) -> Path | None:
        if not self.path.exists():
            return None

        stamp = self._clock().strftime("%Y%m%d-%H%M%S")
        candidate = Path(f"{self.path}.backup-{stamp}")
        suffix = 1
        while candidate.exists():
            candidate = Path(f"{self.path}.backup-{stamp}-{suffix}")
            suffix += 1
        shutil.copy2(self.path, candidate)
        return candidate
