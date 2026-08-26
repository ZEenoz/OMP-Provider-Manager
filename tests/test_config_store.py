from datetime import datetime

import pytest

from omp_manager.config_store import ConfigStore, ConfigValidationError
from omp_manager.models import AppConfig, ModelEntry, Provider


def test_missing_file_loads_empty_config(tmp_path):
    store = ConfigStore(tmp_path / "models.yml")

    assert store.load() == AppConfig()


def test_save_creates_timestamped_backup_and_round_trips(tmp_path):
    path = tmp_path / "models.yml"
    path.write_text("providers: {}\n", encoding="utf-8")
    store = ConfigStore(
        path,
        clock=lambda: datetime(2026, 8, 26, 14, 30, 5),
    )
    config = AppConfig(providers=[Provider(
        id="gateway",
        base_url="https://api.example.com/v1",
        api_key_ref="GATEWAY_API_KEY",
        models=[ModelEntry(id="model")],
    )])

    result = store.save(config)

    assert result.backup_path == tmp_path / "models.yml.backup-20260826-143005"
    assert result.backup_path.read_text(encoding="utf-8") == "providers: {}\n"
    assert store.load() == config


def test_backup_name_gets_suffix_when_timestamp_already_exists(tmp_path):
    path = tmp_path / "models.yml"
    path.write_text("providers: {}\n", encoding="utf-8")
    existing_backup = tmp_path / "models.yml.backup-20260826-143005"
    existing_backup.write_text("older\n", encoding="utf-8")
    store = ConfigStore(
        path,
        clock=lambda: datetime(2026, 8, 26, 14, 30, 5),
    )

    result = store.save(AppConfig())

    assert result.backup_path == tmp_path / "models.yml.backup-20260826-143005-1"


def test_invalid_config_is_not_written(tmp_path):
    path = tmp_path / "models.yml"
    original = "providers: {}\n"
    path.write_text(original, encoding="utf-8")
    store = ConfigStore(path)

    with pytest.raises(ConfigValidationError, match="validation"):
        store.save(AppConfig(providers=[Provider(id="bad id")]))

    assert path.read_text(encoding="utf-8") == original
