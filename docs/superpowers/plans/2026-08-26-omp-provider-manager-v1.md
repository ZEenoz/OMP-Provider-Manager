# OMP Provider Manager V1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and package a Windows Tkinter application that safely manages OMP custom providers in `%USERPROFILE%\\.omp\\agent\\models.yml`.

**Architecture:** Keep domain objects, YAML conversion/validation, filesystem storage, Windows environment persistence, HTTP access, and OMP CLI checks independent from Tkinter. The UI coordinates these services, performs network/CLI work off the main thread, and serializes only environment-variable references for API keys.

**Tech Stack:** Python 3.10+, Tkinter/ttk, PyYAML, `urllib.request`, `winreg`, `subprocess`, pytest, and PyInstaller.

## Global Constraints

- The default target file is `Path.home() / ".omp" / "agent" / "models.yml"`.
- Generated provider API values are limited to `openai-completions`, `openai-responses`, `openai-codex-responses`, `anthropic-messages`, and `google-generative-ai`.
- API keys entered in the GUI are stored in the Windows user environment and never serialized as secret values.
- HTTP and subprocess operations use injected interfaces in tests; tests never call a real provider, OMP installation, or Windows registry.
- Configuration saves validate before writing, create a timestamped backup, write UTF-8 through a sibling temporary file, and replace atomically.
- `/v1/models` is reached by appending `/models` to the configured API root, preserving a configured `/v1` path.
- The CLI check searches PATH for `omp` and runs `omp --version` with a 10-second timeout.
- Runtime code uses only PyYAML as a non-standard runtime dependency; pytest and PyInstaller are development/build dependencies.
- The supplied workspace is not a Git repository, so implementation checkpoints are recorded in this plan instead of creating commits.

## File Map

Create the project below inside `work/omp-provider-manager-v1/`:

```text
main.py
omp_manager/
  __init__.py
  constants.py
  models.py
  yaml_codec.py
  validation.py
  config_store.py
  environment_store.py
  api_client.py
  cli_validator.py
  ui/
    __init__.py
    app.py
    provider_editor.py
    model_dialog.py
    fetch_dialog.py
    preview.py
tests/
  test_project_imports.py
  test_models.py
  test_yaml_codec.py
  test_validation.py
  test_config_store.py
  test_environment_store.py
  test_api_client.py
  test_cli_validator.py
  test_ui_helpers.py
examples/
  models.yml
requirements.txt
requirements-dev.txt
README.md
build.ps1
build.bat
.gitignore
```

`main.py` is only the process entry point. `omp_manager/models.py` owns data structures. `yaml_codec.py` owns safe YAML parsing/serialization. `validation.py` owns user-facing config rules. `config_store.py` owns the target path, backup, and atomic save. `environment_store.py` owns credential persistence. `api_client.py` owns `/models` calls. `cli_validator.py` owns `omp --version`. The `ui/` modules own Tk widgets and orchestration only.

### Task 1: Scaffold the package and import contract

**Files:**
- Create: `tests/test_project_imports.py`
- Create: `omp_manager/__init__.py`
- Create: `omp_manager/constants.py`
- Create: `omp_manager/models.py`
- Create: `omp_manager/yaml_codec.py`
- Create: `omp_manager/validation.py`
- Create: `omp_manager/config_store.py`
- Create: `omp_manager/environment_store.py`
- Create: `omp_manager/api_client.py`
- Create: `omp_manager/cli_validator.py`
- Create: `omp_manager/ui/__init__.py`
- Create: `.gitignore`

**Interfaces:**
- Produces an importable `omp_manager` package and the module names consumed by later tasks.

- [ ] **Step 1: Write the failing import test**

```python
def test_core_modules_are_importable():
    from omp_manager import api_client, cli_validator, config_store, environment_store
    from omp_manager import models, validation, yaml_codec

    assert all(module is not None for module in (
        api_client,
        cli_validator,
        config_store,
        environment_store,
        models,
        validation,
        yaml_codec,
    ))
```

- [ ] **Step 2: Run the test and verify the expected failure**

Run from `work/omp-provider-manager-v1`:

```powershell
python -m pytest tests/test_project_imports.py -q
```

Expected: FAIL with `ModuleNotFoundError: No module named 'omp_manager'`.

- [ ] **Step 3: Create the minimal package scaffold**

Create empty package marker files and module files, plus this constants contract:

```python
# omp_manager/constants.py
SUPPORTED_APIS = (
    "openai-completions",
    "openai-responses",
    "openai-codex-responses",
    "anthropic-messages",
    "google-generative-ai",
)
AUTH_MODES = ("apiKey", "none")
DEFAULT_TIMEOUT_SECONDS = 15.0
OMP_CLI_TIMEOUT_SECONDS = 10.0
```

Use this `.gitignore` content:

```text
__pycache__/
*.py[cod]
.pytest_cache/
.venv/
build/
dist/
*.spec
```

- [ ] **Step 4: Run the import test and confirm it passes**

```powershell
python -m pytest tests/test_project_imports.py -q
```

Expected: PASS with one test passed.

- [ ] **Step 5: Record the scaffold checkpoint**

Confirm the file map exists and leave the test result in the implementation log/plan because the supplied workspace has no Git repository.

### Task 2: Add domain models and safe OMP YAML codec

**Files:**
- Create: `tests/test_models.py`
- Create: `tests/test_yaml_codec.py`
- Modify: `omp_manager/models.py`
- Modify: `omp_manager/yaml_codec.py`

**Interfaces:**
- Produces `ModelEntry`, `Provider`, `AppConfig`, `YamlConfigError`, `load_yaml(text: str) -> AppConfig`, and `dump_yaml(config: AppConfig) -> str`.
- `Provider.id` is the canonical OMP provider key; there is no unsupported provider-level display-name field.

- [ ] **Step 1: Write the failing domain and round-trip tests**

```python
# tests/test_models.py
from omp_manager.models import AppConfig, ModelEntry, Provider


def test_model_and_provider_defaults_are_safe():
    provider = Provider(id="local", base_url="http://127.0.0.1:1234/v1")

    assert provider.api == "openai-completions"
    assert provider.auth == "apiKey"
    assert provider.api_key_ref is None
    assert provider.models == []
    assert ModelEntry(id="model").context_window is None
    assert AppConfig().providers == []
```

```python
# tests/test_yaml_codec.py
from omp_manager.models import AppConfig, ModelEntry, Provider
from omp_manager.yaml_codec import dump_yaml, load_yaml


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
```

- [ ] **Step 2: Run the tests and verify they fail for missing symbols**

```powershell
python -m pytest tests/test_models.py tests/test_yaml_codec.py -q
```

Expected: FAIL with missing `ModelEntry`, `Provider`, and `dump_yaml` symbols.

- [ ] **Step 3: Implement the minimal domain model**

Use dataclasses with `extra` mappings so supported unknown OMP fields can survive an edit:

```python
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ModelEntry:
    id: str
    name: str = ""
    context_window: int | None = None
    max_tokens: int | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class Provider:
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
    providers: list[Provider] = field(default_factory=list)
```

- [ ] **Step 4: Implement safe YAML conversion**

Implement `load_yaml` with `yaml.safe_load`, a custom `SafeLoader` constructor that raises `YamlConfigError` on duplicate mapping keys, and conversion of `baseUrl`, `apiKey`, `authHeader`, `contextWindow`, and `maxTokens`. Implement `dump_yaml` with `yaml.safe_dump(..., sort_keys=False, allow_unicode=True)` and merge `extra` before owned fields so the owned fields win.

Serialize provider authentication as follows:

```python
provider_data = {
    **provider.extra,
    "baseUrl": provider.base_url,
    "api": provider.api,
    "auth": provider.auth,
    "models": [model_to_mapping(model) for model in provider.models],
}
if provider.auth == "apiKey" and provider.api_key_ref:
    provider_data["apiKey"] = provider.api_key_ref
    provider_data["authHeader"] = provider.auth_header
else:
    provider_data.pop("apiKey", None)
    provider_data.pop("authHeader", None)
```

Do not support YAML tags, command execution, or literal secret input in the codec.

- [ ] **Step 5: Run the focused tests and confirm they pass**

```powershell
python -m pytest tests/test_models.py tests/test_yaml_codec.py -q
```

Expected: PASS with all focused tests passing.

### Task 3: Add structured configuration validation

**Files:**
- Create: `tests/test_validation.py`
- Modify: `omp_manager/validation.py`
- Modify: `omp_manager/models.py` to add `ValidationIssue`

**Interfaces:**
- Produces `ValidationIssue(level: str, path: str, message: str)`, `validate_config(config: AppConfig) -> list[ValidationIssue]`, and `has_errors(issues: list[ValidationIssue]) -> bool`.

- [ ] **Step 1: Write failing validation tests**

```python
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
```

- [ ] **Step 2: Run validation tests and verify the expected failure**

```powershell
python -m pytest tests/test_validation.py -q
```

Expected: FAIL because `validate_config` and `ValidationIssue` do not yet exist.

- [ ] **Step 3: Implement the validation rules**

Use `re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", provider.id)`, `urllib.parse.urlparse` for `http`/`https` plus hostname, `SUPPORTED_APIS` for protocol checks, `AUTH_MODES` for auth checks, and a `seen_model_ids` set per provider. Treat missing `api_key_ref` as an error for `apiKey` auth and a non-conventional reference matching `^[A-Za-z_][A-Za-z0-9_]*$` as a warning. Validate optional numeric metadata as positive integers.

Return paths that identify the exact field, for example `providers[0].models[1].maxTokens`. Keep messages free of credential values.

- [ ] **Step 4: Run focused and regression tests**

```powershell
python -m pytest tests/test_models.py tests/test_yaml_codec.py tests/test_validation.py -q
```

Expected: PASS with no warnings or errors.

### Task 4: Add safe file storage, backups, and atomic writes

**Files:**
- Create: `tests/test_config_store.py`
- Modify: `omp_manager/config_store.py`

**Interfaces:**
- Produces `default_config_path() -> Path`, `SaveResult(path: Path, backup_path: Path | None, bytes_written: int)`, `ConfigValidationError`, `ConfigStore(path: Path, clock: Callable[[], datetime] | None = None)`, `ConfigStore.load() -> AppConfig`, and `ConfigStore.save(config: AppConfig) -> SaveResult`.

- [ ] **Step 1: Write failing storage tests**

```python
from datetime import datetime

import pytest

from omp_manager.config_store import ConfigStore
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
        models=[ModelEntry(id="model")],
    )])

    result = store.save(config)

    assert result.backup_path == tmp_path / "models.yml.backup-20260826-143005"
    assert result.backup_path.read_text(encoding="utf-8") == "providers: {}\n"
    assert store.load() == config


def test_invalid_config_is_not_written(tmp_path):
    path = tmp_path / "models.yml"
    original = "providers: {}\n"
    path.write_text(original, encoding="utf-8")
    store = ConfigStore(path)

    from omp_manager.config_store import ConfigValidationError

    with pytest.raises(ConfigValidationError, match="validation"):
        store.save(AppConfig(providers=[Provider(id="bad id")]))

    assert path.read_text(encoding="utf-8") == original
```

- [ ] **Step 2: Run storage tests and verify the expected failure**

```powershell
python -m pytest tests/test_config_store.py -q
```

Expected: FAIL because `ConfigStore` and `SaveResult` are missing.

- [ ] **Step 3: Implement load, backup, and atomic save**

Resolve the default path with:

```python
def default_config_path() -> Path:
    return Path.home() / ".omp" / "agent" / "models.yml"
```

In `save`, call `validate_config` and raise `ConfigValidationError` if any error exists. Create the parent directory, copy the existing file with `shutil.copy2` to the timestamped backup, write YAML to a uniquely named sibling temp file, flush and `os.fsync` it, then call `os.replace(temp_path, target_path)`. If any write/replace step fails, remove only the temp file and leave the original target untouched. If a backup name already exists, append `-1`, `-2`, and so on.

- [ ] **Step 4: Run storage and codec/validation tests**

```powershell
python -m pytest tests/test_yaml_codec.py tests/test_validation.py tests/test_config_store.py -q
```

Expected: PASS with the original file preserved on invalid save.

### Task 5: Add Windows user-environment credential storage

**Files:**
- Create: `tests/test_environment_store.py`
- Modify: `omp_manager/environment_store.py`

**Interfaces:**
- Produces `is_valid_env_name(name: str) -> bool`, an `EnvironmentBackend` protocol, `EnvironmentStore(backend)`, and `create_default_environment_store() -> EnvironmentStore`. Tests define their own in-memory backend.

- [ ] **Step 1: Write failing environment tests**

```python
from omp_manager.environment_store import EnvironmentStore, is_valid_env_name


class MemoryBackend:
    def __init__(self):
        self.values = {}

    def get(self, name):
        return self.values.get(name)

    def set_user(self, name, value):
        self.values[name] = value


def test_environment_store_delegates_without_exposing_values():
    backend = MemoryBackend()
    store = EnvironmentStore(backend)

    store.set_user("GATEWAY_API_KEY", "secret-value")

    assert store.get("GATEWAY_API_KEY") == "secret-value"
    assert backend.values == {"GATEWAY_API_KEY": "secret-value"}


def test_environment_name_validation_accepts_conventional_names_only():
    assert is_valid_env_name("GATEWAY_API_KEY") is True
    assert is_valid_env_name("_PRIVATE") is True
    assert is_valid_env_name("bad-name") is False
    assert is_valid_env_name("123_KEY") is False
```

- [ ] **Step 2: Run environment tests and verify the expected failure**

```powershell
python -m pytest tests/test_environment_store.py -q
```

Expected: FAIL because `EnvironmentStore` and `is_valid_env_name` are missing.

- [ ] **Step 3: Implement the backend abstraction**

Define a protocol with `get(name)` and `set_user(name, value)`. Implement `WindowsRegistryBackend` using `winreg.HKEY_CURRENT_USER` and subkey `Environment`, update `os.environ`, and broadcast `WM_SETTINGCHANGE` with `ctypes` after a successful write. Implement `ProcessEnvironmentBackend` for non-Windows runs and expose a `persistent` flag/message so the UI can explain that only the current process is updated there. Keep `MemoryEnvironmentBackend` in the test module or a test-only helper, not in runtime code.

- [ ] **Step 4: Run focused tests and verify no real registry is touched**

```powershell
python -m pytest tests/test_environment_store.py -q
```

Expected: PASS using only the in-memory backend.

### Task 6: Add the `/models` API client and importer

**Files:**
- Create: `tests/test_api_client.py`
- Modify: `omp_manager/api_client.py`

**Interfaces:**
- Produces `RemoteModel`, `ConnectionResult`, `ApiClient(transport=None, timeout=15.0)`, `build_models_url(base_url: str) -> str`, `ApiClient.fetch_models(provider: Provider, api_key: str | None) -> list[RemoteModel]`, and `ApiClient.test_connection(provider: Provider, api_key: str | None) -> ConnectionResult`.

- [ ] **Step 1: Write failing API tests with a fake transport**

```python
from omp_manager.api_client import ApiClient, build_models_url
from omp_manager.models import Provider


class FakeResponse:
    def __init__(self, status, body):
        self.status = status
        self.body = body

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class FakeTransport:
    def __init__(self, response):
        self.response = response
        self.request = None

    def open(self, request, timeout):
        self.request = request
        return self.response


def test_models_url_preserves_v1_path():
    assert build_models_url("https://api.example.com/v1/") == "https://api.example.com/v1/models"


def test_fetch_models_parses_openai_data_and_bearer_header():
    transport = FakeTransport(FakeResponse(
        200,
        b'{"data":[{"id":"model-a","name":"Model A","contextWindow":8192}]}',
    ))
    client = ApiClient(transport=transport)
    provider = Provider(
        id="gateway",
        base_url="https://api.example.com/v1",
        api_key_ref="GATEWAY_API_KEY",
        auth_header=True,
    )

    models = client.fetch_models(provider, "secret-value")

    assert models[0].id == "model-a"
    assert models[0].name == "Model A"
    assert models[0].context_window == 8192
    assert transport.request.full_url == "https://api.example.com/v1/models"
    assert transport.request.headers["Authorization"] == "Bearer secret-value"


def test_fetch_models_supports_a_bare_list():
    transport = FakeTransport(FakeResponse(200, b'[{"id":"model-a"}]'))

    models = ApiClient(transport=transport).fetch_models(
        Provider(id="local", base_url="http://localhost:1234/v1", auth="none"),
        None,
    )

    assert [(model.id, model.name) for model in models] == [("model-a", "model-a")]


def test_http_failure_does_not_include_the_api_key():
    transport = FakeTransport(FakeResponse(401, b"secret-value should not be echoed"))
    provider = Provider(id="gateway", base_url="https://api.example.com/v1", api_key_ref="KEY")

    try:
        ApiClient(transport=transport).fetch_models(provider, "secret-value")
    except Exception as exc:
        assert "secret-value" not in str(exc)
    else:
        raise AssertionError("expected API error")
```

- [ ] **Step 2: Run API tests and verify the expected failure**

```powershell
python -m pytest tests/test_api_client.py -q
```

Expected: FAIL because the client interfaces are missing.

- [ ] **Step 3: Implement URL construction, headers, parsing, and errors**

Use `urllib.request.Request` with `method="GET"`, `Accept: application/json`, and a fixed user agent. Construct the URL with `base_url.rstrip("/") + "/models"`. Add `Authorization: Bearer <key>` only when `auth == "apiKey"`, a key is available, and `auth_header` is true. Parse either a mapping with a list under `data` or a top-level list. Require a non-empty string `id`; use `name` or `id`; parse only positive integer `contextWindow`/`maxTokens`. Convert `HTTPError`, `URLError`, JSON errors, malformed payloads, and timeouts into `ApiClientError` messages that include status/endpoint but never response bodies or secret values.

`test_connection` should call the same request path and return a result with `ok`, `status_code`, `model_count`, `elapsed_ms`, and a safe message. `fetch_models` should return models for import.

- [ ] **Step 4: Run API tests and the full non-UI suite**

```powershell
python -m pytest tests/test_api_client.py tests/test_yaml_codec.py tests/test_validation.py tests/test_config_store.py tests/test_environment_store.py -q
```

Expected: PASS with no network access outside the fake transport.

### Task 7: Add the OMP CLI availability validator

**Files:**
- Create: `tests/test_cli_validator.py`
- Modify: `omp_manager/cli_validator.py`

**Interfaces:**
- Produces `CliValidationResult(status: str, message: str, version_output: str = "")` and `validate_omp_cli(which=shutil.which, runner=subprocess.run, timeout=10.0) -> CliValidationResult`.

- [ ] **Step 1: Write failing CLI tests**

```python
from types import SimpleNamespace

from omp_manager.cli_validator import validate_omp_cli


def test_cli_validator_reports_version():
    result = validate_omp_cli(
        which=lambda name: "C:/tools/omp.cmd",
        runner=lambda *args, **kwargs: SimpleNamespace(
            returncode=0, stdout="omp 1.2.3\n", stderr=""
        ),
    )

    assert result.status == "available"
    assert result.version_output == "omp 1.2.3"


def test_cli_validator_handles_missing_omp():
    result = validate_omp_cli(which=lambda name: None)

    assert result.status == "not_found"
    assert "PATH" in result.message


def test_cli_validator_handles_nonzero_exit():
    result = validate_omp_cli(
        which=lambda name: "omp",
        runner=lambda *args, **kwargs: SimpleNamespace(
            returncode=1, stdout="", stderr="bad install"
        ),
    )

    assert result.status == "failed"
    assert "bad install" in result.message
```

- [ ] **Step 2: Run the tests and verify the expected failure**

```powershell
python -m pytest tests/test_cli_validator.py -q
```

Expected: FAIL because `validate_omp_cli` is missing.

- [ ] **Step 3: Implement the validator**

Call `which("omp")`; return `not_found` without spawning a process if it returns `None`. Otherwise call `runner(["omp", "--version"], capture_output=True, text=True, timeout=timeout, check=False)`. Strip output, return `available` for zero exit code, `failed` for nonzero exit code, and `timeout` on `subprocess.TimeoutExpired`. Do not include arbitrary environment values or credentials in messages.

- [ ] **Step 4: Run focused and regression tests**

```powershell
python -m pytest tests/test_cli_validator.py tests/test_api_client.py tests/test_config_store.py -q
```

Expected: PASS.

### Task 8: Add pure UI helpers and the Tkinter application

**Files:**
- Create: `tests/test_ui_helpers.py`
- Create: `omp_manager/ui/preview.py`
- Create: `omp_manager/ui/provider_editor.py`
- Create: `omp_manager/ui/model_dialog.py`
- Create: `omp_manager/ui/fetch_dialog.py`
- Create: `omp_manager/ui/app.py`
- Create: `main.py`

**Interfaces:**
- Produces `merge_remote_models(existing: list[ModelEntry], remote: list[RemoteModel]) -> list[ModelEntry]`, `preview_yaml(config: AppConfig) -> str`, `ProviderEditor`, `ModelDialog`, `FetchDialog`, `OMPProviderManagerApp`, and `run() -> None`.

- [ ] **Step 1: Write failing pure-helper tests**

```python
from omp_manager.api_client import RemoteModel
from omp_manager.models import AppConfig, ModelEntry, Provider
from omp_manager.ui.preview import merge_remote_models, preview_yaml


def test_import_merge_preserves_existing_metadata():
    existing = [ModelEntry(id="same", name="Custom", context_window=1234)]
    remote = [
        RemoteModel(id="same", name="Server Name"),
        RemoteModel(id="new", name="New Model"),
    ]

    merged = merge_remote_models(existing, remote)

    assert [(item.id, item.name) for item in merged] == [
        ("same", "Custom"),
        ("new", "New Model"),
    ]
    assert merged[0].context_window == 1234


def test_preview_contains_environment_reference_not_secret():
    text = preview_yaml(AppConfig(providers=[Provider(
        id="gateway",
        base_url="https://api.example.com/v1",
        api_key_ref="GATEWAY_API_KEY",
        models=[ModelEntry(id="model")],
    )]))

    assert "GATEWAY_API_KEY" in text
    assert "apiKey:" in text
    assert "secret" not in text.lower()
```

- [ ] **Step 2: Run UI-helper tests and verify the expected failure**

```powershell
python -m pytest tests/test_ui_helpers.py -q
```

Expected: FAIL because `omp_manager.ui` and the helper functions are missing.

- [ ] **Step 3: Implement the pure helpers**

Implement `merge_remote_models` with an ID index: preserve an existing entry unchanged, append only new IDs, and copy positive remote metadata only for new entries. Implement `preview_yaml` by calling `dump_yaml`; because generated config contains only an environment-variable reference, redact any preserved literal `apiKey` value in a preview copy before dumping.

- [ ] **Step 4: Run helper tests and confirm they pass**

```powershell
python -m pytest tests/test_ui_helpers.py -q
```

Expected: PASS.

- [ ] **Step 5: Implement the provider editor widget**

Build a `ttk.Frame` with:

- Provider ID entry.
- Base URL entry with a `/v1` hint.
- API protocol `ttk.Combobox` bound to `SUPPORTED_APIS`.
- Auth mode combobox bound to `AUTH_MODES`.
- API-key environment-reference entry.
- Password API-key entry used only by Store Key.
- Bearer-header checkbutton.
- Store Key, Test Connection, Fetch Models, Save, and Cancel buttons.
- Read-only status label.

Expose `load_provider(provider)`, `get_provider() -> Provider`, `clear_secret()`, and `set_busy(is_busy)` so the application can coordinate without reading Tk variables from service modules. Disable API-key fields when auth is `none`.

- [ ] **Step 6: Implement model editing dialogs and fetch selection**

`ModelDialog` must edit ID, name, context window, and max tokens, reject invalid positive-integer input before closing, and return a `ModelEntry` or `None`. `FetchDialog` must list remote IDs/names with a Select All toggle and return selected `RemoteModel` objects. It must not display raw response bodies or credentials.

- [ ] **Step 7: Implement the main window orchestration**

Create `OMPProviderManagerApp(root, store=None, api_client=None, environment_store=None, cli_validator=validate_omp_cli)`. On startup load `ConfigStore(default_config_path())`, show provider IDs in a left `Listbox`, and bind the selected provider to the editor and model `Treeview`. Implement Add, Save, Cancel, Delete-with-confirmation, model Add/Edit/Delete, YAML Preview, Validate YAML, Validate OMP CLI, Store Key, Test Connection, and Fetch Models.

Use `concurrent.futures.ThreadPoolExecutor(max_workers=2)` for API/CLI tasks, and return to Tk with `root.after(0, callback, result)`. Resolve the API key from the environment reference immediately before a worker starts. Store Key must validate the reference, call `environment_store.set_user`, clear the password entry, and never add the secret to the provider object.

Before provider switching, deleting, or closing, call a `confirm_discard_or_save()` helper when dirty. On Save, build a candidate `AppConfig`, show structured validation issues, call `ConfigStore.save`, refresh preview, and clear dirty state only after success. The status footer always shows the target path and current operation result.

- [ ] **Step 8: Add the process entry point and smoke import**

Use this entry point:

```python
from omp_manager.ui.app import run


if __name__ == "__main__":
    run()
```

Run the focused helper tests and import check:

```powershell
python -m pytest tests/test_project_imports.py tests/test_ui_helpers.py -q
python -c "import main; print('main import ok')"
```

Expected: PASS and `main import ok`. If a desktop session is available, manually open and close the window once to verify the layout.

### Task 9: Add examples, dependency metadata, README, and build scripts

**Files:**
- Create: `requirements.txt`
- Create: `requirements-dev.txt`
- Create: `examples/models.yml`
- Create: `README.md`
- Create: `build.ps1`
- Create: `build.bat`
- Modify: `.gitignore`
- Create: `tests/test_project_metadata.py`

**Interfaces:**
- Produces a documented install path, a safe example file, and a one-file Windows PyInstaller build.

- [ ] **Step 1: Write failing metadata tests**

```python
from pathlib import Path


ROOT = Path(__file__).parents[1]


def test_runtime_requirements_are_present():
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")

    assert "PyYAML" in requirements
    assert "pytest" not in requirements.lower()


def test_example_has_no_real_secret_shape():
    example = (ROOT / "examples" / "models.yml").read_text(encoding="utf-8")

    assert "apiKey: OMP_EXAMPLE_API_KEY" in example
    assert "sk-" not in example


def test_build_scripts_reference_the_entry_point():
    assert "main.py" in (ROOT / "build.ps1").read_text(encoding="utf-8")
    assert "build.ps1" in (ROOT / "build.bat").read_text(encoding="utf-8")
```

- [ ] **Step 2: Run metadata tests and verify the expected failure**

```powershell
python -m pytest tests/test_project_metadata.py -q
```

Expected: FAIL because the metadata files do not yet exist.

- [ ] **Step 3: Add dependency files and safe example**

Use:

```text
# requirements.txt
PyYAML>=6.0,<7
```

```text
# requirements-dev.txt
pytest>=8.0,<9
pyinstaller>=6.0,<7
```

Use this example content:

```yaml
providers:
  example-gateway:
    baseUrl: https://api.example.com/v1
    api: openai-completions
    auth: apiKey
    apiKey: OMP_EXAMPLE_API_KEY
    authHeader: true
    models:
      - id: example-model
        name: Example Model
        contextWindow: 128000
        maxTokens: 16384
```

- [ ] **Step 4: Write the README**

Document, in Thai-friendly plain language with exact command blocks:

1. Python 3.10+ and Windows prerequisites.
2. `python -m venv .venv`, activation, and `python -m pip install -r requirements.txt`.
3. `python main.py` first run and target path.
4. Provider ID, `/v1` base URL, protocol, `auth: none`, and API-key environment-variable workflow.
5. How Fetch Models imports `/v1/models` results and how manual models work.
6. How Test Connection, Validate YAML, Validate OMP CLI, and backups work.
7. Security note: never paste a real key into YAML or README; the password field is write-only and stored in Windows user environment.
8. `python -m pytest -q` and build commands.
9. Troubleshooting for missing PyYAML, missing OMP, unset environment variables, 401/403, invalid JSON, and a provider that does not expose `/v1/models`.

- [ ] **Step 5: Add the PyInstaller scripts**

`build.ps1` must use `$PSScriptRoot`, stop on errors, optionally remove only the project-local `build` and `dist` directories when `-Clean` is passed, install runtime and dev requirements, and run:

```powershell
python -m PyInstaller --noconfirm --clean --onefile --windowed --name OMPProviderManager main.py
```

`build.bat` must call `powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build.ps1" %*` and preserve the exit code. Do not copy the user's `%USERPROFILE%\\.omp` directory into the build.

- [ ] **Step 6: Run metadata tests**

```powershell
python -m pytest tests/test_project_metadata.py -q
```

Expected: PASS.

### Task 10: Run complete verification and create the downloadable artifact

**Files:**
- Modify: the specific implementation or documentation file named by a failing verification command, with a regression test added before the fix.
- Create: `outputs/OMPProviderManager-v1.zip` outside the project folder.

**Interfaces:**
- Produces a verified source project and a ZIP deliverable containing the complete project, excluding local virtual environments, build caches, test caches, and user secrets.

- [ ] **Step 1: Install runtime and development dependencies in the project environment**

Run from `work/omp-provider-manager-v1`:

```powershell
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

If package installation is blocked by the environment, request permission for the dependency installation rather than weakening the project requirements.

- [ ] **Step 2: Run the complete test suite**

```powershell
python -m pytest -q
```

Expected: exit code 0, all tests passing, and no traceback or warning caused by the project.

- [ ] **Step 3: Run syntax and import verification**

```powershell
python -m compileall -q .
python -c "import main; from omp_manager.config_store import default_config_path; print(default_config_path())"
```

Expected: exit code 0 and a path ending in `.omp\\agent\\models.yml`.

- [ ] **Step 4: Run the Windows build script**

```powershell
.\build.ps1 -Clean
```

Expected: exit code 0 and `dist/OMPProviderManager.exe` exists. If PyInstaller cannot be installed in the current environment, record the exact blocker and still verify all source/test requirements; do not claim the EXE build succeeded.

- [ ] **Step 5: Perform the manual desktop smoke check when a Windows desktop is available**

Open `dist/OMPProviderManager.exe` or `python main.py`, add a keyless provider and model, preview YAML, save to a temporary target injected through a test harness, run Validate YAML, verify no GUI freeze during fake network work, and close with/without dirty changes to verify prompts.

- [ ] **Step 6: Create the ZIP deliverable**

From the parent `work` directory, compress only the project source files and docs:

```powershell
Compress-Archive -Path 'omp-provider-manager-v1\*' -DestinationPath '..\outputs\OMPProviderManager-v1.zip' -Force
```

Before compression, confirm the project contains no `.venv`, `__pycache__`, `.pytest_cache`, real `models.yml`, API-key strings, or user-specific paths. Verify the ZIP contains `README.md`, `main.py`, `omp_manager`, `tests`, `requirements.txt`, `build.ps1`, and `examples/models.yml`.

- [ ] **Step 7: Final requirements checklist**

Confirm each item from the approved design: file path management, add/edit/delete provider, API key through Windows user environment, protocol selector, `/v1/models` fetch, manual model editor, connection test, YAML preview, YAML validation, automatic backups, `omp --version` validation, modular source structure, requirements files, README, PyInstaller script, tests, and downloadable ZIP.
