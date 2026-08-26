# OMP Provider Manager V1 Design

## Goal

Build a Windows desktop utility that lets a user safely create and maintain OMP custom providers in `%USERPROFILE%\\.omp\\agent\\models.yml` without hand-editing YAML or placing API secrets in that file.

## Scope

V1 includes:

- Provider add, edit, delete, and selection.
- Provider fields for canonical ID, base URL, API protocol, authentication mode, API-key environment-variable name, and bearer-header behavior.
- Manual model add, edit, delete, and duplicate prevention.
- Model discovery through `GET {baseUrl}/models`, where a base URL ending in `/v1` produces `/v1/models`.
- Connection testing against the same endpoint.
- YAML preview and local schema validation.
- Windows user-environment storage for API-key values.
- Timestamped automatic backups and atomic file replacement.
- OMP CLI availability validation through `omp --version`.
- Automated tests for the non-visual application logic.
- A PyInstaller build script and Windows usage documentation.

V1 does not edit OMP project-level settings, model roles, credentials stored in OMP's database, provider-specific custom headers, or runtime discovery settings beyond importing the `/models` response into explicit model entries. Those areas can be added later without changing the core file and API abstractions.

## Design decisions

### Technology

The application uses Python 3.10+ with the standard-library Tkinter/ttk UI, PyYAML for safe YAML parsing and serialization, `urllib.request` for HTTP, `winreg` plus a Windows settings-change broadcast for persistent user environment variables, and `subprocess` for the OMP CLI check. The runtime dependency list stays intentionally small.

### Configuration target

The default target is resolved at runtime as:

```text
Path.home() / ".omp" / "agent" / "models.yml"
```

The file path is injected into the storage service, so tests can use a temporary directory and future versions can support an alternate OMP profile without changing the UI.

### OMP schema alignment

The generated provider shape is:

```yaml
providers:
  my-gateway:
    baseUrl: https://api.example.com/v1
    api: openai-completions
    auth: apiKey
    apiKey: MY_GATEWAY_API_KEY
    authHeader: true
    models:
      - id: fast-model
        name: Fast Model
        contextWindow: 128000
        maxTokens: 16384
```

For a keyless provider, the generated shape omits `apiKey` and uses `auth: none`. The API protocol selector is limited to the V1 values needed by the UI:

- `openai-completions`
- `openai-responses`
- `openai-codex-responses`
- `anthropic-messages`
- `google-generative-ai`

These values and the `apiKey`, `auth`, `authHeader`, `baseUrl`, and model metadata fields follow the current OMP custom-provider documentation. The authoritative references are the OMP repository's [provider documentation](https://github.com/can1357/oh-my-pi/blob/main/docs/providers.md) and [model/provider configuration documentation](https://github.com/can1357/oh-my-pi/blob/main/docs/models.md).

## Architecture

The application is split into small modules with explicit boundaries:

```text
main.py
  -> ui/app.py
       -> config_store.py -> yaml_codec.py -> validation.py
       -> api_client.py
       -> environment_store.py
       -> cli_validator.py
```

### Domain models

`models.py` contains dataclasses with no Tkinter or filesystem dependencies:

- `ModelEntry`: `id: str`, `name: str`, `context_window: int | None`, `max_tokens: int | None`, and preserved unknown fields.
- `Provider`: `id: str`, `base_url: str`, `api: str`, `auth: str`, `api_key_ref: str | None`, `auth_header: bool`, `models: list[ModelEntry]`, and preserved unknown fields. The provider ID is also the UI label because current OMP custom-provider configuration does not define a provider-level display-name field.
- `AppConfig`: `providers: list[Provider]`.
- `ValidationIssue`: severity, path, and human-readable message.

The UI edits domain objects and sends complete objects to services; services never depend on Tkinter variables.

### Configuration storage

`config_store.py` owns:

1. Resolving the default path.
2. Loading YAML through `yaml_codec.py`.
3. Converting mappings into domain objects.
4. Creating a backup before replacing an existing file.
5. Writing UTF-8 YAML through a sibling temporary file and `os.replace`.

Backups use the format `models.yml.backup-YYYYMMDD-HHMMSS`. The original file is left in place if validation or writing fails. Existing OMP fields outside the V1 editor are retained in an `extra` mapping when safely representable; the editor only changes fields it owns.

### YAML codec and validation

`yaml_codec.py` uses `yaml.safe_load` and `yaml.safe_dump`, rejects duplicate YAML mapping keys, and maps between YAML naming (`baseUrl`, `contextWindow`, `maxTokens`) and Python naming. It never evaluates YAML tags or shell commands.

`validation.py` checks:

- Root is a mapping containing `providers`.
- Provider IDs are unique and match `^[A-Za-z0-9][A-Za-z0-9._-]*$`.
- Provider IDs are used as the non-empty display labels in the UI.
- Base URLs use `http` or `https` and have a host.
- API values are one of the V1 selector values.
- Auth is `apiKey` or `none`.
- `apiKey` auth has a non-empty environment-variable reference; the reference is warned if it is not a conventional Windows variable name but remains compatible with OMP's env-name-or-literal behavior when loading an existing file.
- `authHeader` is boolean when present.
- Models are a list, model IDs are non-empty and unique within a provider, and optional numeric metadata is positive.
- Unknown OMP fields preserved from an existing file remain mappings/lists/scalars that PyYAML can safely serialize.

Validation returns structured issues rather than raising for expected user mistakes. Save is allowed only when there are no errors; warnings are shown but do not block saving.

### HTTP client

`api_client.py` exposes a transport-injected `fetch_models(provider, api_key)` operation and a `test_connection(provider, api_key)` operation. The default transport uses `urllib.request.urlopen` with a 15-second timeout.

URL construction strips trailing slashes from `baseUrl` and appends `/models`, preserving a path such as `/v1`. Authentication is applied only when the provider uses `apiKey` and bearer-header behavior is enabled. Responses accept either:

```json
{"data": [{"id": "model-a", "name": "Model A"}]}
```

or:

```json
[{"id": "model-a", "name": "Model A"}]
```

The importer requires a non-empty string `id`, uses `name` when present and otherwise falls back to `id`, and leaves metadata blank when the endpoint does not provide positive numeric values. HTTP status errors, invalid JSON, malformed model entries, and timeouts become user-readable service errors with secrets removed from messages.

### Windows environment storage

`environment_store.py` provides a small interface for `get(name)`, `set_user(name, value)`, and `is_valid_name(name)`. On Windows, `set_user` writes `HKCU\\Environment`, updates the current process environment, and broadcasts `WM_SETTINGCHANGE` so newly launched processes can see the change. Tests use an injected backend and never modify the real user registry. On non-Windows systems, the fallback updates the current process only and clearly reports that persistence is unavailable.

The API-key text box is write-only from the application's perspective: it is used only when the user chooses to store a value and is cleared after a successful operation. The value is never placed in the domain model, YAML preview, logs, exception text, or test fixtures.

### OMP CLI validator

`cli_validator.py` uses `shutil.which("omp")` and then runs `omp --version` with captured text output and a 10-second timeout. It returns one of available, not found, timed out, or failed with the safe combined output. It does not assume a version-specific config-validation subcommand; local YAML validation is the configuration gate.

## User experience

The main window contains:

1. A left provider list showing provider IDs with Add, Edit, and Delete actions.
2. A provider editor with Save/Cancel, protocol and auth comboboxes, an API-key reference field, a password field, a Store Key action, and Test Connection/Fetch Models actions.
3. A model table showing ID, name, context window, and max tokens, plus Add/Edit/Delete actions.
4. A YAML Preview tab or pane that refreshes from the current in-memory configuration and visibly replaces any secret-like `apiKey` value with the environment-variable reference or `[redacted]`.
5. A status area showing validation errors, warnings, operation progress, and the target path.

The editor maintains a dirty flag. Switching providers, deleting, closing, or loading a new file while dirty asks whether to save, discard, or cancel. Network and CLI actions disable only their relevant buttons, execute off the UI thread, and return results to the Tk event loop.

### Save flow

1. The UI collects the form and model table into a `Provider`.
2. The validation service returns issues.
3. Errors keep the editor open and focus the first invalid field.
4. Warnings are displayed in the status area.
5. A valid configuration is copied into `AppConfig` and saved by `ConfigStore`.
6. `ConfigStore` creates a timestamped backup if the target exists, writes a temporary file, replaces the target atomically, refreshes the preview, and clears the dirty flag.

### Fetch flow

1. The UI creates a provider snapshot and resolves its environment-variable reference.
2. The worker calls `GET {baseUrl}/models`.
3. The UI shows a selectable result list with ID and name.
4. Importing merges new IDs with existing explicit model entries and never deletes or silently overwrites existing metadata.
5. The imported entries remain editable before save.

## Testing strategy

Tests live under `tests/` and use temporary paths, fake HTTP transports, fake environment backends, and fake process runners. No test requires a real API key, a real provider, a real OMP installation, or a live Windows registry.

The test suite covers:

- Domain-to-YAML and YAML-to-domain conversion.
- Duplicate-key rejection and schema validation errors/warnings.
- Base URL normalization and both supported `/models` response shapes.
- Bearer header creation without exposing the key in errors.
- HTTP error, invalid JSON, malformed response, and timeout handling.
- Provider/model duplicate prevention and metadata preservation during import.
- Save backup naming, atomic replacement, and failure safety.
- Environment name validation and user-backend delegation.
- OMP executable discovery, version output, missing executable, timeout, and nonzero exit.

The UI has a lightweight startup smoke check that imports all modules and can instantiate the root window when a display is available. GUI layout details remain manual verification because Tk window managers differ across Windows themes and DPI settings.

## Packaging and documentation

The project contains:

- `requirements.txt` for runtime dependencies.
- `requirements-dev.txt` for pytest and PyInstaller.
- `build.ps1` for a repeatable Windows one-file build.
- `build.bat` as a double-click wrapper around the PowerShell build.
- `README.md` with installation, first-run, security, YAML, troubleshooting, testing, and packaging instructions.
- `examples/models.yml` with safe placeholder values only.

The PyInstaller entry point is `main.py`, the executable name is `OMPProviderManager.exe`, and build artifacts are written to `dist/`. The build script fails clearly when Python or dependency installation is unavailable and does not include real user configuration or secrets in the package.

## Success criteria

The V1 is accepted when all of the following are true:

- The source project launches with `python main.py` on Windows with Python and runtime dependencies installed.
- A user can add, edit, and delete providers and models through the UI.
- Save produces valid OMP YAML at `%USERPROFILE%\\.omp\\agent\\models.yml`.
- API secrets entered into the app are stored in the Windows user environment and never serialized as secret values.
- Fetch Models and Test Connection work with both supported `/models` JSON shapes and show actionable errors otherwise.
- YAML preview and local validation reflect the exact in-memory configuration.
- Existing files are protected by timestamped backups and atomic writes.
- The OMP CLI check reports `omp --version` availability without crashing when OMP is not installed.
- Automated tests pass, the project imports cleanly, and the PyInstaller build script is documented and runnable on Windows.
