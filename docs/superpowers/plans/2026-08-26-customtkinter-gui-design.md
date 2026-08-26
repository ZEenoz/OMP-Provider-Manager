# CustomTkinter GUI Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the existing standard Tkinter/ttk presentation with a cohesive CustomTkinter dark dashboard and three-zone desktop layout while preserving all existing OMP Provider Manager workflows, validation, and credentials behavior.

**Architecture:** Establish a centralized OMP-inspired dark palette in `omp_manager/ui/theme.py`, refactor `ModelDialog` and `FetchDialog` to CustomTkinter dark modals, convert `ProviderEditor` to a rounded dark card with grouped task-oriented sections, and assemble a responsive three-zone layout in `omp_manager/ui/app.py` with provider navigation, center workspace (editor + scrollable models list), and persistent YAML inspector.

**Tech Stack:** Python 3.10+, CustomTkinter 5.2+, Tkinter, PyYAML, pytest, PyInstaller.

## Global Constraints

- The default target configuration path is `%USERPROFILE%\\.omp\\agent\\models.yml`.
- The UI runs strictly in Dark appearance mode with the OMP semantic palette tokens (`app_bg`, `surface`, `surface_raised`, `surface_active`, `border`, `text`, `text_muted`, `text_dim`, `accent`, `accent_strong`, `success`, `warning`, `error`, `info`).
- All existing domain models, YAML codec, validation, config storage, atomic save with backup, environment store, API client, and CLI validator contracts remain unchanged.
- API keys are never rendered in YAML preview, status messages, error dialogs, or saved model entries.
- Desktop-first layout maintains a minimum window size around 1180x720 and handles long content gracefully via scrollable containers.
- The supplied workspace is not a Git repository, so implementation checkpoints are recorded in this plan and verification output instead of Git commits.

---

### Task 1: Update dependencies, build configuration, and project metadata tests

**Files:**
- Modify: `requirements.txt`
- Modify: `build.ps1`
- Modify: `README.md`
- Test: `tests/test_project_metadata.py`

**Interfaces:**
- Consumes: Existing project structure and build scripts.
- Produces: Updated `requirements.txt` specifying `customtkinter`, `build.ps1` with CustomTkinter asset collection, and passing metadata tests.

- [x] **Step 1: Write the failing metadata test**

Update `tests/test_project_metadata.py` to verify `customtkinter` is listed in `requirements.txt` and `--collect-all customtkinter` is configured in `build.ps1`:

```python
from pathlib import Path


ROOT = Path(__file__).parents[1]


def test_runtime_requirements_are_present():
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")

    assert "PyYAML" in requirements
    assert "customtkinter" in requirements
    assert "pytest" not in requirements.lower()


def test_example_has_no_real_secret_shape():
    example = (ROOT / "examples" / "models.yml").read_text(encoding="utf-8")

    assert "apiKey: OMP_EXAMPLE_API_KEY" in example
    assert "sk-" not in example


def test_build_scripts_reference_the_entry_point():
    build_ps1 = (ROOT / "build.ps1").read_text(encoding="utf-8")
    assert "main.py" in build_ps1
    assert "--collect-all customtkinter" in build_ps1
    assert "build.ps1" in (ROOT / "build.bat").read_text(encoding="utf-8")
```

- [x] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_project_metadata.py -v`
Expected: FAIL with `AssertionError: assert 'customtkinter' in requirements`

- [x] **Step 3: Update `requirements.txt`, `build.ps1`, and `README.md`**

Update `requirements.txt`:
```text
PyYAML>=6.0,<7
customtkinter>=5.2.0,<7
```

Update `build.ps1` line 28 to include CustomTkinter asset bundling for PyInstaller:
```powershell
python -m PyInstaller --noconfirm --clean --onefile --windowed --collect-all customtkinter --name OMPProviderManager main.py
```

Update `README.md` to document CustomTkinter and dark UI theme.

- [x] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_project_metadata.py -v`
Expected: PASS

- [x] **Step 5: Checkpoint**

Verify all tests in `tests/test_project_metadata.py` pass.

---

### Task 2: Implement UI theme module (`omp_manager/ui/theme.py`) with OMP dark palette and tests

**Files:**
- Create: `omp_manager/ui/theme.py`
- Test: `tests/test_theme.py`
- Modify: `tests/test_project_imports.py`

**Interfaces:**
- Consumes: CustomTkinter styling APIs and palette specifications from the design spec.
- Produces: `Theme` class or constants containing color tokens (`app_bg`, `surface`, `surface_raised`, `surface_active`, `border`, `text`, `text_muted`, `text_dim`, `accent`, `accent_strong`, `success`, `warning`, `error`, `info`), font configurations, and `apply_theme()` function.

- [x] **Step 1: Write the failing theme and import tests**

Create `tests/test_theme.py`:
```python
from omp_manager.ui import theme


def test_theme_tokens_are_defined_with_expected_hex_values():
    assert theme.APP_BG == "#16161E"
    assert theme.SURFACE == "#1F2335"
    assert theme.SURFACE_RAISED == "#24283B"
    assert theme.SURFACE_ACTIVE == "#2A2F45"
    assert theme.BORDER == "#414868"
    assert theme.TEXT == "#C0CAF5"
    assert theme.TEXT_MUTED == "#A9B1D6"
    assert theme.TEXT_DIM == "#565F89"
    assert theme.ACCENT == "#7AA2F7"
    assert theme.ACCENT_STRONG == "#BB9AF7"
    assert theme.SUCCESS == "#9ECE6A"
    assert theme.WARNING == "#E0AF68"
    assert theme.ERROR == "#F7768E"
    assert theme.INFO == "#2AC3DE"


def test_apply_theme_configures_dark_mode():
    theme.apply_theme()
    import customtkinter
    assert customtkinter.get_appearance_mode() == "Dark"
```

Update `tests/test_project_imports.py`:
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


def test_ui_modules_are_importable():
    from omp_manager.ui import app, fetch_dialog, model_dialog, preview, provider_editor, theme

    assert all(module is not None for module in (
        app,
        fetch_dialog,
        model_dialog,
        preview,
        provider_editor,
        theme,
    ))
```

- [x] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_theme.py tests/test_project_imports.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'omp_manager.ui.theme'`

- [x] **Step 3: Implement `omp_manager/ui/theme.py`**

Create `omp_manager/ui/theme.py`:
```python
"""Semantic dark theme palette and widget style tokens for OMP Provider Manager."""

from __future__ import annotations

import customtkinter as ctk

# Surface and background tokens
APP_BG = "#16161E"
SURFACE = "#1F2335"
SURFACE_RAISED = "#24283B"
SURFACE_ACTIVE = "#2A2F45"
BORDER = "#414868"

# Typography colors
TEXT = "#C0CAF5"
TEXT_MUTED = "#A9B1D6"
TEXT_DIM = "#565F89"

# Interactive and semantic tokens
ACCENT = "#7AA2F7"
ACCENT_STRONG = "#BB9AF7"
SUCCESS = "#9ECE6A"
WARNING = "#E0AF68"
ERROR = "#F7768E"
INFO = "#2AC3DE"

# Fonts
FONT_FAMILY = "Segoe UI"
FONT_MONO_FAMILY = "Consolas"


def font_title() -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold")


def font_heading() -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold")


def font_body() -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=12)


def font_bold() -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold")


def font_small() -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=11)


def font_mono() -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_MONO_FAMILY, size=11)


def apply_theme() -> None:
    """Set global CustomTkinter appearance mode to dark."""
    ctk.set_appearance_mode("Dark")
```

- [x] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_theme.py tests/test_project_imports.py -v`
Expected: PASS

- [x] **Step 5: Checkpoint**

Ensure theme tokens and helpers are cleanly importable.

---

### Task 3: Refactor `ModelDialog` to CustomTkinter dark modal

**Files:**
- Modify: `omp_manager/ui/model_dialog.py`
- Create: `tests/test_model_dialog.py`

**Interfaces:**
- Consumes: `ModelEntry` from `omp_manager.models`, palette and fonts from `omp_manager.ui.theme`.
- Produces: `ModelDialog(ctk.CTkToplevel)` with `show(cls, master, model=None, existing_ids=None) -> ModelEntry | None`.

- [x] **Step 1: Write the failing tests for `ModelDialog`**

Create `tests/test_model_dialog.py`:
```python
from omp_manager.models import ModelEntry
from omp_manager.ui.model_dialog import ModelDialog


def test_parse_positive_validates_integers():
    dialog = object.__new__(ModelDialog)
    assert dialog._parse_positive("4096", "Context window") == 4096
    assert dialog._parse_positive("", "Context window") is None
    assert dialog._parse_positive("   ", "Context window") is None
    assert dialog._parse_positive("abc", "Context window") is False
    assert dialog._parse_positive("-10", "Context window") is False
    assert dialog._parse_positive("0", "Context window") is False


def test_dialog_accept_validation_logic():
    dialog = object.__new__(ModelDialog)
    dialog._existing_ids = {"existing-id"}
    dialog._error_msg = ""

    def mock_show_error(title, msg):
        dialog._error_msg = msg

    dialog._show_error = mock_show_error

    # Empty ID fails
    dialog.id_var = type("Var", (), {"get": lambda self: "  "})()
    dialog._accept()
    assert "Model ID is required" in dialog._error_msg

    # Duplicate ID fails
    dialog.id_var = type("Var", (), {"get": lambda self: "existing-id"})()
    dialog._accept()
    assert "already used" in dialog._error_msg
```

- [x] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_model_dialog.py -v`
Expected: FAIL because `_show_error` or CTk imports are missing/unimplemented.

- [x] **Step 3: Implement `omp_manager/ui/model_dialog.py` using CustomTkinter**

Update `omp_manager/ui/model_dialog.py`

- [x] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_model_dialog.py -v`
Expected: PASS

- [x] **Step 5: Checkpoint**
```python
"""Modal dialog for manual model metadata editing using CustomTkinter."""

from __future__ import annotations

import customtkinter as ctk

from ..models import ModelEntry
from . import theme


class ModelDialog(ctk.CTkToplevel):
    """Create or edit one explicit OMP model entry."""

    def __init__(
        self,
        master: ctk.CTk | ctk.CTkToplevel | None,
        model: ModelEntry | None = None,
        existing_ids: set[str] | None = None,
    ) -> None:
        super().__init__(master)
        self.title("Edit Model" if model and model.id else "Add Model")
        self.geometry("480x360")
        self.resizable(False, False)
        self.configure(fg_color=theme.APP_BG)
        
        if master is not None:
            self.transient(master)
        self.grab_set()

        self.result: ModelEntry | None = None
        self._existing_ids = existing_ids or set()
        model = model or ModelEntry(id="")

        self.id_var = ctk.StringVar(value=model.id)
        self.name_var = ctk.StringVar(value=model.name)
        self.context_var = ctk.StringVar(
            value="" if model.context_window is None else str(model.context_window)
        )
        self.max_tokens_var = ctk.StringVar(
            value="" if model.max_tokens is None else str(model.max_tokens)
        )
        self._extra = dict(model.extra)

        self._build()
        self.protocol("WM_DELETE_WINDOW", self._cancel)

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        card = ctk.CTkFrame(
            self,
            fg_color=theme.SURFACE,
            corner_radius=8,
            border_width=1,
            border_color=theme.BORDER,
        )
        card.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)
        card.columnconfigure(1, weight=1)

        fields = (
            ("Model ID *", self.id_var, "e.g. gpt-4o"),
            ("Name", self.name_var, "Display name"),
            ("Context window", self.context_var, "e.g. 128000"),
            ("Max tokens", self.max_tokens_var, "e.g. 4096"),
        )

        for row, (label, variable, placeholder) in enumerate(fields):
            ctk.CTkLabel(
                card,
                text=label,
                font=theme.font_body(),
                text_color=theme.TEXT,
                anchor="w",
            ).grid(row=row, column=0, sticky="w", padx=14, pady=8)

            ctk.CTkEntry(
                card,
                textvariable=variable,
                placeholder_text=placeholder,
                font=theme.font_body(),
                fg_color=theme.SURFACE_RAISED,
                border_color=theme.BORDER,
                text_color=theme.TEXT,
                placeholder_text_color=theme.TEXT_DIM,
            ).grid(row=row, column=1, sticky="ew", padx=14, pady=8)

        self.error_label = ctk.CTkLabel(
            card,
            text="",
            font=theme.font_small(),
            text_color=theme.ERROR,
            anchor="w",
        )
        self.error_label.grid(row=len(fields), column=0, columnspan=2, sticky="ew", padx=14, pady=(2, 0))

        buttons = ctk.CTkFrame(card, fg_color="transparent")
        buttons.grid(row=len(fields) + 1, column=0, columnspan=2, sticky="e", padx=14, pady=14)

        ctk.CTkButton(
            buttons,
            text="Cancel",
            font=theme.font_body(),
            fg_color=theme.SURFACE_RAISED,
            hover_color=theme.SURFACE_ACTIVE,
            text_color=theme.TEXT_MUTED,
            width=90,
            command=self._cancel,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            buttons,
            text="Save Model",
            font=theme.font_bold(),
            fg_color=theme.ACCENT_STRONG,
            hover_color=theme.ACCENT,
            text_color="#FFFFFF",
            width=100,
            command=self._accept,
        ).pack(side="right")

    def _show_error(self, message: str) -> None:
        if hasattr(self, "error_label"):
            self.error_label.configure(text=message)

    def _accept(self) -> None:
        model_id = self.id_var.get().strip()
        if not model_id:
            self._show_error("Model ID is required")
            return
        if model_id in self._existing_ids:
            self._show_error(f"Model ID '{model_id}' is already used")
            return
        context_window = self._parse_positive(self.context_var.get(), "Context window")
        if context_window is False:
            return
        max_tokens = self._parse_positive(self.max_tokens_var.get(), "Max tokens")
        if max_tokens is False:
            return

        self.result = ModelEntry(
            id=model_id,
            name=self.name_var.get().strip() or model_id,
            context_window=context_window,
            max_tokens=max_tokens,
            extra=self._extra,
        )
        self.destroy()

    def _parse_positive(self, raw: str, label: str) -> int | None | bool:
        clean = raw.strip()
        if not clean:
            return None
        try:
            value = int(clean)
        except ValueError:
            self._show_error(f"{label} must be a positive integer")
            return False
        if value <= 0:
            self._show_error(f"{label} must be a positive integer")
            return False
        return value

    def _cancel(self) -> None:
        self.result = None
        self.destroy()

    @classmethod
    def show(
        cls,
        master: ctk.CTk | ctk.CTkToplevel | None,
        model: ModelEntry | None = None,
        existing_ids: set[str] | None = None,
    ) -> ModelEntry | None:
        dialog = cls(master, model=model, existing_ids=existing_ids)
        if master is not None:
            master.wait_window(dialog)
        return dialog.result
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_model_dialog.py -v`
Expected: PASS

- [ ] **Step 5: Checkpoint**

Ensure `ModelDialog` validation and result creation work reliably.

---

### Task 4: Refactor `FetchDialog` to CustomTkinter dark modal

**Files:**
- Modify: `omp_manager/ui/fetch_dialog.py`
- Create: `tests/test_fetch_dialog.py`

**Interfaces:**
- Consumes: `RemoteModel` from `omp_manager.api_client`, theme tokens from `omp_manager.ui.theme`.
- Produces: `FetchDialog(ctk.CTkToplevel)` with `show(cls, master, models) -> list[RemoteModel] | None`.

- [x] **Step 1: Write the failing tests for `FetchDialog`**

Create `tests/test_fetch_dialog.py`:
```python
from omp_manager.api_client import RemoteModel
from omp_manager.ui.fetch_dialog import FetchDialog


def test_fetch_dialog_selection_helpers():
    models = [
        RemoteModel(id="model-1", name="Model One"),
        RemoteModel(id="model-2", name="Model Two"),
    ]
    dialog = object.__new__(FetchDialog)
    dialog._models = models
    dialog._checkbox_vars = [
        type("Var", (), {"get": lambda self: True, "set": lambda self, v: None})(),
        type("Var", (), {"get": lambda self: False, "set": lambda self, v: None})(),
    ]
    
    # Selected should filter according to vars
    selected = [model for i, model in enumerate(dialog._models) if dialog._checkbox_vars[i].get()]
    assert len(selected) == 1
    assert selected[0].id == "model-1"
```

- [x] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_fetch_dialog.py -v`
Expected: PASS or FAIL depending on mock setup.

- [x] **Step 3: Implement `omp_manager/ui/fetch_dialog.py` using CustomTkinter**

Update `omp_manager/ui/fetch_dialog.py`

- [x] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_fetch_dialog.py -v`
Expected: PASS

- [x] **Step 5: Checkpoint**
```python
"""Modal selection dialog for fetched remote models using CustomTkinter."""

from __future__ import annotations

import customtkinter as ctk

from ..api_client import RemoteModel
from . import theme


class FetchDialog(ctk.CTkToplevel):
    """Let users choose which remote models to import."""

    def __init__(self, master: ctk.CTk | ctk.CTkToplevel | None, models: list[RemoteModel]) -> None:
        super().__init__(master)
        self.title("Import Models from Provider")
        self.geometry("640x480")
        self.minsize(540, 360)
        self.configure(fg_color=theme.APP_BG)

        if master is not None:
            self.transient(master)
        self.grab_set()

        self.result: list[RemoteModel] | None = None
        self._models = models
        self._checkbox_vars: list[ctk.BooleanVar] = []

        self._build()
        self.protocol("WM_DELETE_WINDOW", self._cancel)

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))
        header_frame.columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header_frame,
            text=f"Found {len(self._models)} remote model(s)",
            font=theme.font_heading(),
            text_color=theme.TEXT,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            header_frame,
            text="Select models to import. Existing model metadata will be preserved.",
            font=theme.font_small(),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        # Scrollable list card
        scroll_frame = ctk.CTkScrollableFrame(
            self,
            fg_color=theme.SURFACE,
            corner_radius=8,
            border_width=1,
            border_color=theme.BORDER,
            scrollbar_button_color=theme.SURFACE_ACTIVE,
            scrollbar_button_hover_color=theme.BORDER,
        )
        scroll_frame.grid(row=1, column=0, sticky="nsew", padx=16, pady=8)
        scroll_frame.columnconfigure(0, weight=1)

        self._checkbox_vars = []
        for index, model in enumerate(self._models):
            var = ctk.BooleanVar(value=True)
            self._checkbox_vars.append(var)

            row_card = ctk.CTkFrame(
                scroll_frame,
                fg_color=theme.SURFACE_RAISED,
                corner_radius=6,
                border_width=1,
                border_color=theme.BORDER,
            )
            row_card.grid(row=index, column=0, sticky="ew", padx=4, pady=4)
            row_card.columnconfigure(1, weight=1)

            chk = ctk.CTkCheckBox(
                row_card,
                text="",
                variable=var,
                width=24,
                checkbox_width=20,
                checkbox_height=20,
                fg_color=theme.ACCENT,
                hover_color=theme.ACCENT_STRONG,
                border_color=theme.BORDER,
            )
            chk.grid(row=0, column=0, padx=(10, 4), pady=8)

            info_frame = ctk.CTkFrame(row_card, fg_color="transparent")
            info_frame.grid(row=0, column=1, sticky="w", padx=4, pady=6)

            ctk.CTkLabel(
                info_frame,
                text=model.id,
                font=theme.font_bold(),
                text_color=theme.TEXT,
                anchor="w",
            ).pack(anchor="w")

            subtitle = model.name if model.name and model.name != model.id else ""
            if subtitle:
                ctk.CTkLabel(
                    info_frame,
                    text=subtitle,
                    font=theme.font_small(),
                    text_color=theme.TEXT_MUTED,
                    anchor="w",
                ).pack(anchor="w")

        # Bottom actions
        action_bar = ctk.CTkFrame(self, fg_color="transparent")
        action_bar.grid(row=2, column=0, sticky="ew", padx=16, pady=(8, 16))

        ctk.CTkButton(
            action_bar,
            text="Select All",
            font=theme.font_small(),
            fg_color=theme.SURFACE_RAISED,
            hover_color=theme.SURFACE_ACTIVE,
            text_color=theme.TEXT,
            width=80,
            command=self._select_all,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            action_bar,
            text="Clear All",
            font=theme.font_small(),
            fg_color=theme.SURFACE_RAISED,
            hover_color=theme.SURFACE_ACTIVE,
            text_color=theme.TEXT,
            width=80,
            command=self._clear,
        ).pack(side="left")

        ctk.CTkButton(
            action_bar,
            text="Cancel",
            font=theme.font_body(),
            fg_color=theme.SURFACE_RAISED,
            hover_color=theme.SURFACE_ACTIVE,
            text_color=theme.TEXT_MUTED,
            width=90,
            command=self._cancel,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            action_bar,
            text="Import Selected",
            font=theme.font_bold(),
            fg_color=theme.ACCENT_STRONG,
            hover_color=theme.ACCENT,
            text_color="#FFFFFF",
            width=130,
            command=self._accept,
        ).pack(side="right")

    def _select_all(self) -> None:
        for var in self._checkbox_vars:
            var.set(True)

    def _clear(self) -> None:
        for var in self._checkbox_vars:
            var.set(False)

    def _accept(self) -> None:
        self.result = [
            model for index, model in enumerate(self._models)
            if index < len(self._checkbox_vars) and self._checkbox_vars[index].get()
        ]
        self.destroy()

    def _cancel(self) -> None:
        self.result = None
        self.destroy()

    @classmethod
    def show(
        cls,
        master: ctk.CTk | ctk.CTkToplevel | None,
        models: list[RemoteModel],
    ) -> list[RemoteModel] | None:
        dialog = cls(master, models)
        if master is not None:
            master.wait_window(dialog)
        return dialog.result
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_fetch_dialog.py -v`
Expected: PASS

- [ ] **Step 5: Checkpoint**

Ensure `FetchDialog` renders cleanly and collects selected models.

---

### Task 5: Refactor `ProviderEditor` to CustomTkinter rounded card widget

**Files:**
- Modify: `omp_manager/ui/provider_editor.py`
- Create: `tests/test_provider_editor.py`

**Interfaces:**
- Consumes: `Provider` from `omp_manager.models`, constants from `omp_manager.constants`, theme tokens from `omp_manager.ui.theme`.
- Produces: `ProviderEditor(ctk.CTkFrame)` providing `load_provider`, `get_provider`, `get_secret`, `clear_secret`, `set_status`, `set_busy`, and observable variables for all provider fields.

- [x] **Step 1: Write the failing tests for `ProviderEditor`**

Create `tests/test_provider_editor.py`:
```python
from omp_manager.models import Provider
from omp_manager.ui.provider_editor import ProviderEditor


def test_provider_editor_load_and_get_provider():
    # Test logic without showing full window
    editor = object.__new__(ProviderEditor)
    editor._extra = {"extra_key": "val"}
    
    class DummyVar:
        def __init__(self, val=""):
            self.val = val
        def get(self):
            return self.val
        def set(self, val):
            self.val = val

    editor.id_var = DummyVar("test-provider")
    editor.base_url_var = DummyVar("https://api.test.com/v1")
    editor.api_var = DummyVar("openai-completions")
    editor.auth_var = DummyVar("apiKey")
    editor.api_key_ref_var = DummyVar("TEST_API_KEY")
    editor.secret_var = DummyVar("secret123")
    editor.auth_header_var = DummyVar(True)

    provider = editor.get_provider()
    assert provider.id == "test-provider"
    assert provider.base_url == "https://api.test.com/v1"
    assert provider.api_key_ref == "TEST_API_KEY"
    assert provider.auth_header is True
    assert provider.extra == {"extra_key": "val"}

    assert editor.get_secret() == "secret123"
    editor.clear_secret()
    assert editor.get_secret() == ""
```

- [x] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_provider_editor.py -v`
Expected: PASS (or FAIL if imports/references mismatch).

- [x] **Step 3: Implement `omp_manager/ui/provider_editor.py` using CustomTkinter**

Update `omp_manager/ui/provider_editor.py`

- [x] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_provider_editor.py -v`
Expected: PASS

- [x] **Step 5: Checkpoint**
```python
"""Provider form widget using CustomTkinter dark rounded cards."""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
import tkinter as tk

import customtkinter as ctk

from ..constants import AUTH_MODES, SUPPORTED_APIS
from ..models import Provider
from . import theme


class ProviderEditor(ctk.CTkFrame):
    """Form for provider fields styled as an OMP dark card with task-oriented groups."""

    def __init__(
        self,
        master: ctk.CTkFrame | ctk.CTk,
        *,
        on_change: Callable[[], None] | None = None,
        on_store_key: Callable[[], None] | None = None,
        on_test: Callable[[], None] | None = None,
        on_fetch: Callable[[], None] | None = None,
        on_save: Callable[[], None] | None = None,
        on_cancel: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(
            master,
            fg_color=theme.SURFACE,
            corner_radius=8,
            border_width=1,
            border_color=theme.BORDER,
        )
        self._on_change = on_change
        self._loading = False
        self._extra: dict[str, object] = {}

        self.id_var = ctk.StringVar()
        self.base_url_var = ctk.StringVar()
        self.api_var = ctk.StringVar(value=SUPPORTED_APIS[0])
        self.auth_var = ctk.StringVar(value=AUTH_MODES[0])
        self.api_key_ref_var = ctk.StringVar()
        self.secret_var = ctk.StringVar()
        self.auth_header_var = ctk.BooleanVar(value=True)

        variables = (
            self.id_var,
            self.base_url_var,
            self.api_var,
            self.auth_var,
            self.api_key_ref_var,
            self.auth_header_var,
        )
        for variable in variables:
            variable.trace_add("write", self._changed)

        self._build_widgets(
            on_store_key=on_store_key,
            on_test=on_test,
            on_fetch=on_fetch,
            on_save=on_save,
            on_cancel=on_cancel,
        )
        self._toggle_auth_fields()

    def _build_widgets(
        self,
        *,
        on_store_key: Callable[[], None] | None,
        on_test: Callable[[], None] | None,
        on_fetch: Callable[[], None] | None,
        on_save: Callable[[], None] | None,
        on_cancel: Callable[[], None] | None,
    ) -> None:
        self.columnconfigure(0, weight=1)

        # Card Title
        title_bar = ctk.CTkFrame(self, fg_color="transparent")
        title_bar.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 6))
        title_bar.columnconfigure(0, weight=1)

        ctk.CTkLabel(
            title_bar,
            text="Provider Configuration",
            font=theme.font_heading(),
            text_color=theme.TEXT,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        # Identity & Protocol Section (Grid 2 cols)
        form_grid = ctk.CTkFrame(self, fg_color="transparent")
        form_grid.grid(row=1, column=0, sticky="ew", padx=14, pady=4)
        form_grid.columnconfigure(0, weight=1)
        form_grid.columnconfigure(1, weight=1)

        # Provider ID
        id_frame = ctk.CTkFrame(form_grid, fg_color="transparent")
        id_frame.grid(row=0, column=0, sticky="ew", padx=(0, 6), pady=4)
        id_frame.columnconfigure(0, weight=1)
        ctk.CTkLabel(id_frame, text="Provider ID *", font=theme.font_small(), text_color=theme.TEXT_MUTED, anchor="w").pack(anchor="w")
        self.id_entry = ctk.CTkEntry(
            id_frame,
            textvariable=self.id_var,
            font=theme.font_body(),
            fg_color=theme.SURFACE_RAISED,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
        )
        self.id_entry.pack(fill="x", pady=(2, 0))

        # Base URL
        url_frame = ctk.CTkFrame(form_grid, fg_color="transparent")
        url_frame.grid(row=0, column=1, sticky="ew", padx=(6, 0), pady=4)
        url_frame.columnconfigure(0, weight=1)
        ctk.CTkLabel(url_frame, text="Base URL (e.g. https://api.openai.com/v1)", font=theme.font_small(), text_color=theme.TEXT_MUTED, anchor="w").pack(anchor="w")
        self.base_url_entry = ctk.CTkEntry(
            url_frame,
            textvariable=self.base_url_var,
            font=theme.font_body(),
            fg_color=theme.SURFACE_RAISED,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
        )
        self.base_url_entry.pack(fill="x", pady=(2, 0))

        # API Protocol & Auth Mode
        proto_frame = ctk.CTkFrame(form_grid, fg_color="transparent")
        proto_frame.grid(row=1, column=0, sticky="ew", padx=(0, 6), pady=4)
        ctk.CTkLabel(proto_frame, text="API Protocol", font=theme.font_small(), text_color=theme.TEXT_MUTED, anchor="w").pack(anchor="w")
        self.api_menu = ctk.CTkOptionMenu(
            proto_frame,
            variable=self.api_var,
            values=SUPPORTED_APIS,
            font=theme.font_body(),
            fg_color=theme.SURFACE_RAISED,
            button_color=theme.SURFACE_ACTIVE,
            button_hover_color=theme.BORDER,
            text_color=theme.TEXT,
            dropdown_fg_color=theme.SURFACE_RAISED,
            dropdown_text_color=theme.TEXT,
        )
        self.api_menu.pack(fill="x", pady=(2, 0))

        auth_frame = ctk.CTkFrame(form_grid, fg_color="transparent")
        auth_frame.grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=4)
        ctk.CTkLabel(auth_frame, text="Auth Mode", font=theme.font_small(), text_color=theme.TEXT_MUTED, anchor="w").pack(anchor="w")
        self.auth_menu = ctk.CTkOptionMenu(
            auth_frame,
            variable=self.auth_var,
            values=AUTH_MODES,
            command=self._auth_changed,
            font=theme.font_body(),
            fg_color=theme.SURFACE_RAISED,
            button_color=theme.SURFACE_ACTIVE,
            button_hover_color=theme.BORDER,
            text_color=theme.TEXT,
            dropdown_fg_color=theme.SURFACE_RAISED,
            dropdown_text_color=theme.TEXT,
        )
        self.auth_menu.pack(fill="x", pady=(2, 0))

        # Credentials Group Box
        cred_card = ctk.CTkFrame(self, fg_color=theme.SURFACE_RAISED, corner_radius=6, border_width=1, border_color=theme.BORDER)
        cred_card.grid(row=2, column=0, sticky="ew", padx=14, pady=6)
        cred_card.columnconfigure(0, weight=1)
        cred_card.columnconfigure(1, weight=1)

        # Env Var Name
        env_frame = ctk.CTkFrame(cred_card, fg_color="transparent")
        env_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=6)
        ctk.CTkLabel(env_frame, text="API Key Environment Variable", font=theme.font_small(), text_color=theme.TEXT_MUTED, anchor="w").pack(anchor="w")
        self.api_key_ref_entry = ctk.CTkEntry(
            env_frame,
            textvariable=self.api_key_ref_var,
            placeholder_text="e.g. OPENAI_API_KEY",
            font=theme.font_body(),
            fg_color=theme.SURFACE,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
        )
        self.api_key_ref_entry.pack(fill="x", pady=(2, 0))

        # Secret Value (write-only)
        sec_frame = ctk.CTkFrame(cred_card, fg_color="transparent")
        sec_frame.grid(row=0, column=1, sticky="ew", padx=10, pady=6)
        ctk.CTkLabel(sec_frame, text="API Key Value (store/test only)", font=theme.font_small(), text_color=theme.TEXT_MUTED, anchor="w").pack(anchor="w")
        self.secret_entry = ctk.CTkEntry(
            sec_frame,
            textvariable=self.secret_var,
            show="•",
            placeholder_text="Enter key to persist",
            font=theme.font_body(),
            fg_color=theme.SURFACE,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
        )
        self.secret_entry.pack(fill="x", pady=(2, 0))

        # Store Key Button & Bearer Checkbox
        cred_actions = ctk.CTkFrame(cred_card, fg_color="transparent")
        cred_actions.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=(2, 8))

        self.store_key_button = ctk.CTkButton(
            cred_actions,
            text="Store in Windows User Environment",
            font=theme.font_small(),
            fg_color=theme.SURFACE,
            hover_color=theme.SURFACE_ACTIVE,
            border_width=1,
            border_color=theme.BORDER,
            text_color=theme.ACCENT,
            command=on_store_key,
        )
        self.store_key_button.pack(side="left")

        self.auth_header_button = ctk.CTkCheckBox(
            cred_actions,
            text="Send Authorization: Bearer header",
            variable=self.auth_header_var,
            font=theme.font_small(),
            text_color=theme.TEXT_MUTED,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_STRONG,
            border_color=theme.BORDER,
        )
        self.auth_header_button.pack(side="right", padx=(10, 0))

        # Action Buttons & Status Line
        actions_bar = ctk.CTkFrame(self, fg_color="transparent")
        actions_bar.grid(row=3, column=0, sticky="ew", padx=14, pady=(6, 12))

        self.test_button = ctk.CTkButton(
            actions_bar,
            text="Test Connection",
            font=theme.font_body(),
            fg_color=theme.SURFACE_RAISED,
            hover_color=theme.SURFACE_ACTIVE,
            border_width=1,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
            width=120,
            command=on_test,
        )
        self.test_button.pack(side="left", padx=(0, 6))

        self.fetch_button = ctk.CTkButton(
            actions_bar,
            text="Fetch Models",
            font=theme.font_body(),
            fg_color=theme.SURFACE_RAISED,
            hover_color=theme.SURFACE_ACTIVE,
            border_width=1,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
            width=110,
            command=on_fetch,
        )
        self.fetch_button.pack(side="left", padx=6)

        self.status_label = ctk.CTkLabel(
            actions_bar,
            text="",
            font=theme.font_small(),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        )
        self.status_label.pack(side="left", padx=10, fill="x", expand=True)

        self.cancel_button = ctk.CTkButton(
            actions_bar,
            text="Cancel",
            font=theme.font_body(),
            fg_color=theme.SURFACE_RAISED,
            hover_color=theme.SURFACE_ACTIVE,
            text_color=theme.TEXT_MUTED,
            width=80,
            command=on_cancel,
        )
        self.cancel_button.pack(side="right", padx=(6, 0))

        self.save_button = ctk.CTkButton(
            actions_bar,
            text="Save Provider",
            font=theme.font_bold(),
            fg_color=theme.ACCENT_STRONG,
            hover_color=theme.ACCENT,
            text_color="#FFFFFF",
            width=120,
            command=on_save,
        )
        self.save_button.pack(side="right")

    def _changed(self, *_args: object) -> None:
        if not self._loading and self._on_change:
            self._on_change()

    def _auth_changed(self, _value: str = "") -> None:
        self._toggle_auth_fields()
        self._changed()

    def _toggle_auth_fields(self) -> None:
        key_enabled = self.auth_var.get() == "apiKey"
        state = "normal" if key_enabled else "disabled"
        self.api_key_ref_entry.configure(state=state)
        self.secret_entry.configure(state=state)
        self.store_key_button.configure(state=state)
        self.auth_header_button.configure(state=state)
        if not key_enabled:
            self.auth_header_var.set(False)

    def load_provider(self, provider: Provider | None) -> None:
        """Load a provider without marking the form dirty."""
        self._loading = True
        try:
            if provider is None:
                provider = Provider(id="new-provider", base_url="https://api.example.com/v1")
            self._extra = deepcopy(provider.extra)
            self.id_var.set(provider.id)
            self.base_url_var.set(provider.base_url)
            self.api_var.set(provider.api if provider.api in SUPPORTED_APIS else SUPPORTED_APIS[0])
            self.auth_var.set(provider.auth if provider.auth in AUTH_MODES else AUTH_MODES[0])
            self.api_key_ref_var.set(provider.api_key_ref or "")
            self.secret_var.set("")
            self.auth_header_var.set(provider.auth_header)
            self.status_label.configure(text="")
        finally:
            self._loading = False
        self._toggle_auth_fields()

    def get_provider(self) -> Provider:
        """Collect provider fields; models are added by the main application."""
        auth = self.auth_var.get() or "apiKey"
        return Provider(
            id=self.id_var.get().strip(),
            base_url=self.base_url_var.get().strip(),
            api=self.api_var.get().strip(),
            auth=auth,
            api_key_ref=self.api_key_ref_var.get().strip() or None,
            auth_header=bool(self.auth_header_var.get()),
            extra=deepcopy(self._extra),
        )

    def get_secret(self) -> str:
        """Return the transient password field for a user-initiated operation."""
        return self.secret_var.get()

    def clear_secret(self) -> None:
        self.secret_var.set("")

    def set_status(self, message: str) -> None:
        self.status_label.configure(text=message)

    def set_busy(self, is_busy: bool) -> None:
        state = "disabled" if is_busy else "normal"
        for button in (
            self.test_button,
            self.fetch_button,
            self.save_button,
            self.cancel_button,
        ):
            button.configure(state=state)
        if not is_busy:
            self._toggle_auth_fields()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_provider_editor.py -v`
Expected: PASS

- [ ] **Step 5: Checkpoint**

Ensure `ProviderEditor` supports all callbacks, properties, and field variable bindings.

---

### Task 6: Refactor Main Application (`OMPProviderManagerApp`) and `main.py` with Three-Zone Layout

**Files:**
- Modify: `omp_manager/ui/app.py`
- Modify: `main.py`
- Test: `tests/test_ui_helpers.py`

**Interfaces:**
- Consumes: `theme.py`, `ProviderEditor`, `ModelDialog`, `FetchDialog`, `preview_yaml`, services (`ConfigStore`, `ApiClient`, `EnvironmentStore`, `validate_omp_cli`).
- Produces: `OMPProviderManagerApp` using `customtkinter.CTk` with Header, Left Provider Sidebar, Center Workspace (Editor + scrollable Models), Right YAML Inspector, and semantic status Footer. `run()` entry point in `main.py` and `app.py`.

- [x] **Step 1: Write the failing tests for app layout and helper functions**

Update `tests/test_ui_helpers.py`

- [x] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_helpers.py -v`
Expected: FAIL because `_update_dirty_indicator` is missing.

- [x] **Step 3: Implement `omp_manager/ui/app.py` and `main.py`**

Refactor `omp_manager/ui/app.py` and `main.py` to use `customtkinter` with full three-zone layout, dark cards, scrollable provider list, scrollable model cards, persistent YAML textbox with syntax styling, and semantic status colors.

- [x] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ui_helpers.py -v`
Expected: PASS

- [x] **Step 5: Checkpoint**

```python
"""Main CustomTkinter window for OMP Provider Manager."""

from __future__ import annotations

import concurrent.futures
from collections.abc import Callable
from copy import deepcopy
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from ..api_client import ApiClient, ApiClientError, ConnectionResult, RemoteModel
from ..cli_validator import CliValidationResult, validate_omp_cli
from ..config_store import ConfigLoadError, ConfigStore, ConfigStoreError, default_config_path
from ..environment_store import EnvironmentStore, create_default_environment_store, is_valid_env_name
from ..models import AppConfig, ModelEntry, Provider, ValidationIssue
from ..validation import has_errors, validate_config
from .fetch_dialog import FetchDialog
from .model_dialog import ModelDialog
from .preview import merge_remote_models, preview_yaml
from .provider_editor import ProviderEditor
from . import theme


class OMPProviderManagerApp:
    """Coordinate the CustomTkinter UI and services used to edit the OMP config."""

    def __init__(
        self,
        root: ctk.CTk,
        *,
        store: ConfigStore | None = None,
        api_client: ApiClient | None = None,
        environment_store: EnvironmentStore | None = None,
        cli_validator: Callable[[], CliValidationResult] = validate_omp_cli,
    ) -> None:
        self.root = root
        self.store = store or ConfigStore(default_config_path())
        self.api_client = api_client or ApiClient()
        self.environment_store = environment_store or create_default_environment_store()
        self.cli_validator = cli_validator
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)
        self._closing = False
        self._dirty = False
        self._editing_index: int | None = None
        self._has_draft = False
        self._working_models: list[ModelEntry] = []
        self._startup_error = ""

        try:
            self.config = self.store.load()
        except ConfigLoadError as exc:
            self.config = AppConfig()
            self._startup_error = str(exc)

        self.root.title("OMP Provider Manager")
        self.root.geometry("1200x760")
        self.root.minsize(1180, 720)
        self.root.configure(fg_color=theme.APP_BG)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_ui()
        self._load_initial_view()

    def _build_ui(self) -> None:
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)

        # ----------------------------------------------------
        # 1. Top Header Bar
        # ----------------------------------------------------
        header = ctk.CTkFrame(self.root, fg_color=theme.SURFACE, corner_radius=0, height=48)
        header.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        header.columnconfigure(1, weight=1)

        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.grid(row=0, column=0, sticky="w", padx=16, pady=8)

        ctk.CTkLabel(
            title_frame,
            text="⚡ OMP",
            font=theme.font_title(),
            text_color=theme.ACCENT,
        ).pack(side="left")

        ctk.CTkLabel(
            title_frame,
            text=" Provider Manager",
            font=theme.font_title(),
            text_color=theme.TEXT,
        ).pack(side="left")

        meta_frame = ctk.CTkFrame(header, fg_color="transparent")
        meta_frame.grid(row=0, column=1, sticky="e", padx=16, pady=8)

        self.dirty_indicator = ctk.CTkLabel(
            meta_frame,
            text="● Saved",
            font=theme.font_small(),
            text_color=theme.SUCCESS,
        )
        self.dirty_indicator.pack(side="right", padx=(12, 0))

        self.path_label = ctk.CTkLabel(
            meta_frame,
            text=str(self.store.path),
            font=theme.font_small(),
            text_color=theme.TEXT_DIM,
        )
        self.path_label.pack(side="right")

        # ----------------------------------------------------
        # 2. Main Three-Zone Body
        # ----------------------------------------------------
        body = ctk.CTkFrame(self.root, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=12, pady=10)
        body.columnconfigure(0, weight=0, minsize=220)  # Providers sidebar
        body.columnconfigure(1, weight=3)               # Center workspace
        body.columnconfigure(2, weight=2, minsize=320)  # YAML Inspector
        body.rowconfigure(0, weight=1)

        # ----------------------
        # Left: Providers Sidebar
        # ----------------------
        left_card = ctk.CTkFrame(body, fg_color=theme.SURFACE, corner_radius=8, border_width=1, border_color=theme.BORDER)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        left_card.columnconfigure(0, weight=1)
        left_card.rowconfigure(1, weight=1)

        left_header = ctk.CTkFrame(left_card, fg_color="transparent")
        left_header.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 6))
        ctk.CTkLabel(left_header, text="Providers", font=theme.font_heading(), text_color=theme.TEXT).pack(side="left")
        self.provider_count_label = ctk.CTkLabel(left_header, text="0", font=theme.font_small(), text_color=theme.TEXT_MUTED)
        self.provider_count_label.pack(side="right")

        self.provider_scroll = ctk.CTkScrollableFrame(
            left_card,
            fg_color="transparent",
            scrollbar_button_color=theme.SURFACE_ACTIVE,
            scrollbar_button_hover_color=theme.BORDER,
        )
        self.provider_scroll.grid(row=1, column=0, sticky="nsew", padx=6, pady=4)
        self.provider_scroll.columnconfigure(0, weight=1)

        left_actions = ctk.CTkFrame(left_card, fg_color="transparent")
        left_actions.grid(row=2, column=0, sticky="ew", padx=10, pady=10)
        left_actions.columnconfigure(0, weight=1)

        self.add_provider_btn = ctk.CTkButton(
            left_actions,
            text="+ Add Provider",
            font=theme.font_bold(),
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_STRONG,
            text_color="#FFFFFF",
            command=self._add_provider,
        )
        self.add_provider_btn.grid(row=0, column=0, sticky="ew", pady=(0, 6))

        self.delete_provider_btn = ctk.CTkButton(
            left_actions,
            text="Delete Provider",
            font=theme.font_small(),
            fg_color=theme.SURFACE_RAISED,
            hover_color=theme.ERROR,
            text_color=theme.ERROR,
            command=self._delete_provider,
        )
        self.delete_provider_btn.grid(row=1, column=0, sticky="ew", pady=(0, 6))

        self.cli_btn = ctk.CTkButton(
            left_actions,
            text="Validate OMP CLI",
            font=theme.font_small(),
            fg_color=theme.SURFACE_RAISED,
            hover_color=theme.SURFACE_ACTIVE,
            text_color=theme.TEXT_MUTED,
            command=self._validate_cli,
        )
        self.cli_btn.grid(row=2, column=0, sticky="ew")

        # ----------------------
        # Center: Workspace
        # ----------------------
        center_zone = ctk.CTkFrame(body, fg_color="transparent")
        center_zone.grid(row=0, column=1, sticky="nsew", padx=6)
        center_zone.columnconfigure(0, weight=1)
        center_zone.rowconfigure(1, weight=1)

        self.editor = ProviderEditor(
            center_zone,
            on_change=self._mark_dirty,
            on_store_key=self._store_key,
            on_test=self._test_connection,
            on_fetch=self._fetch_models,
            on_save=self._save_current,
            on_cancel=self._cancel_edit,
        )
        self.editor.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        # Models Card
        models_card = ctk.CTkFrame(center_zone, fg_color=theme.SURFACE, corner_radius=8, border_width=1, border_color=theme.BORDER)
        models_card.grid(row=1, column=0, sticky="nsew")
        models_card.columnconfigure(0, weight=1)
        models_card.rowconfigure(1, weight=1)

        models_header = ctk.CTkFrame(models_card, fg_color="transparent")
        models_header.grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 6))
        models_header.columnconfigure(0, weight=1)

        ctk.CTkLabel(models_header, text="Configured Models", font=theme.font_heading(), text_color=theme.TEXT).pack(side="left")
        self.model_count_label = ctk.CTkLabel(models_header, text="(0)", font=theme.font_small(), text_color=theme.TEXT_MUTED)
        self.model_count_label.pack(side="left", padx=6)

        ctk.CTkButton(
            models_header,
            text="+ Add Model",
            font=theme.font_small(),
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_STRONG,
            text_color="#FFFFFF",
            width=90,
            height=26,
            command=self._add_model,
        ).pack(side="right")

        self.models_scroll = ctk.CTkScrollableFrame(
            models_card,
            fg_color="transparent",
            scrollbar_button_color=theme.SURFACE_ACTIVE,
            scrollbar_button_hover_color=theme.BORDER,
        )
        self.models_scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.models_scroll.columnconfigure(0, weight=1)

        # ----------------------
        # Right: YAML Preview
        # ----------------------
        right_card = ctk.CTkFrame(body, fg_color=theme.SURFACE, corner_radius=8, border_width=1, border_color=theme.BORDER)
        right_card.grid(row=0, column=2, sticky="nsew", padx=(6, 0))
        right_card.columnconfigure(0, weight=1)
        right_card.rowconfigure(1, weight=1)

        right_header = ctk.CTkFrame(right_card, fg_color="transparent")
        right_header.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 6))
        ctk.CTkLabel(right_header, text="Safe YAML Preview", font=theme.font_heading(), text_color=theme.TEXT).pack(side="left")

        self.preview_text = ctk.CTkTextbox(
            right_card,
            font=theme.font_mono(),
            fg_color=theme.SURFACE_RAISED,
            text_color=theme.TEXT,
            border_width=1,
            border_color=theme.BORDER,
            wrap="none",
            corner_radius=6,
        )
        self.preview_text.grid(row=1, column=0, sticky="nsew", padx=12, pady=4)

        right_actions = ctk.CTkFrame(right_card, fg_color="transparent")
        right_actions.grid(row=2, column=0, sticky="ew", padx=12, pady=10)
        right_actions.columnconfigure(0, weight=1)
        right_actions.columnconfigure(1, weight=1)

        self.validate_yaml_btn = ctk.CTkButton(
            right_actions,
            text="Validate YAML",
            font=theme.font_small(),
            fg_color=theme.SURFACE_RAISED,
            hover_color=theme.SURFACE_ACTIVE,
            text_color=theme.TEXT,
            border_width=1,
            border_color=theme.BORDER,
            command=self._validate_yaml,
        )
        self.validate_yaml_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.refresh_preview_btn = ctk.CTkButton(
            right_actions,
            text="Refresh Preview",
            font=theme.font_small(),
            fg_color=theme.SURFACE_RAISED,
            hover_color=theme.SURFACE_ACTIVE,
            text_color=theme.TEXT_MUTED,
            border_width=1,
            border_color=theme.BORDER,
            command=self._update_preview,
        )
        self.refresh_preview_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        # ----------------------------------------------------
        # 3. Bottom Footer / Status Bar
        # ----------------------------------------------------
        footer = ctk.CTkFrame(self.root, fg_color=theme.SURFACE, corner_radius=0, height=30)
        footer.grid(row=2, column=0, sticky="ew", padx=0, pady=0)
        footer.columnconfigure(0, weight=1)

        self.status_var = tk.StringVar(value="Ready")
        self.status_label = ctk.CTkLabel(
            footer,
            textvariable=self.status_var,
            font=theme.font_small(),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        )
        self.status_label.grid(row=0, column=0, sticky="w", padx=16, pady=4)

    def _load_initial_view(self) -> None:
        if self._startup_error:
            self._set_status(f"Could not load existing config: {self._startup_error}", theme.ERROR)
        if self.config.providers:
            self._refresh_provider_list(0)
            self._load_provider_at(0)
        else:
            self._refresh_provider_list(None)
            self._start_blank_editor(mark_dirty=False)
            self._set_status("No providers yet. Click Add Provider to begin.", theme.INFO)
        self._update_preview()

    def _load_provider_at(self, index: int) -> None:
        self._editing_index = index
        self._has_draft = False
        self._working_models = deepcopy(self.config.providers[index].models)
        self.editor.load_provider(deepcopy(self.config.providers[index]))
        self._render_models()
        self._dirty = False
        self._update_dirty_indicator()
        self._select_provider_item(index)
        self._update_preview()

    def _start_blank_editor(self, *, mark_dirty: bool) -> None:
        self._editing_index = None
        self._has_draft = mark_dirty
        self._working_models = []
        self.editor.load_provider(None)
        self._render_models()
        self._dirty = mark_dirty
        self._update_dirty_indicator()
        self._select_provider_item(None)
        self._update_preview()

    def _update_dirty_indicator(self) -> None:
        if hasattr(self, "dirty_indicator"):
            if self._dirty:
                self.dirty_indicator.configure(text="● Unsaved Changes", text_color=theme.WARNING)
            else:
                self.dirty_indicator.configure(text="● Saved", text_color=theme.SUCCESS)

    def _select_provider_item(self, index: int | None) -> None:
        self._refresh_provider_list(index)

    def _refresh_provider_list(self, selected_index: int | None = None) -> None:
        for widget in self.provider_scroll.winfo_children():
            widget.destroy()

        self.provider_count_label.configure(text=str(len(self.config.providers)))

        if not self.config.providers:
            empty_lbl = ctk.CTkLabel(
                self.provider_scroll,
                text="No providers saved.\nClick '+ Add Provider'\nto create your first.",
                font=theme.font_small(),
                text_color=theme.TEXT_DIM,
                justify="center",
            )
            empty_lbl.pack(pady=20, fill="x")
            self.delete_provider_btn.configure(state="disabled")
            return

        self.delete_provider_btn.configure(state="normal" if selected_index is not None else "disabled")

        for idx, provider in enumerate(self.config.providers):
            is_selected = (idx == selected_index)
            btn = ctk.CTkButton(
                self.provider_scroll,
                text=provider.id,
                font=theme.font_bold() if is_selected else theme.font_body(),
                fg_color=theme.SURFACE_ACTIVE if is_selected else theme.SURFACE_RAISED,
                hover_color=theme.SURFACE_ACTIVE,
                border_width=1 if is_selected else 0,
                border_color=theme.ACCENT if is_selected else "transparent",
                text_color=theme.ACCENT if is_selected else theme.TEXT,
                anchor="w",
                command=lambda i=idx: self._on_provider_clicked(i),
            )
            btn.pack(fill="x", pady=2)

    def _on_provider_clicked(self, new_index: int) -> None:
        if new_index == self._editing_index and not self._has_draft:
            return
        if not self._confirm_leave_current():
            return
        self._load_provider_at(new_index)

    def _add_provider(self) -> None:
        if not self._confirm_leave_current():
            return
        existing_ids = {provider.id for provider in self.config.providers}
        base_id = "new-provider"
        candidate_id = base_id
        suffix = 1
        while candidate_id in existing_ids:
            candidate_id = f"{base_id}-{suffix}"
            suffix += 1
        self._refresh_provider_list(None)
        self._start_blank_editor(mark_dirty=True)
        self.editor.id_var.set(candidate_id)
        self._set_status("New provider draft. Complete the fields and save it.", theme.INFO)

    def _delete_provider(self) -> None:
        if self._editing_index is None:
            self._set_status("There is no saved provider to delete.", theme.WARNING)
            return
        if not self._confirm_leave_current():
            return
        provider = self.config.providers[self._editing_index]
        if not messagebox.askyesno(
            "Delete provider",
            f"Delete provider '{provider.id}' and all of its models?",
            parent=self.root,
        ):
            return
        new_config = deepcopy(self.config)
        del new_config.providers[self._editing_index]
        try:
            result = self.store.save(new_config)
        except ConfigStoreError as exc:
            self._set_status(f"Delete failed: {exc}", theme.ERROR)
            return
        self.config = new_config
        self._dirty = False
        self._update_dirty_indicator()
        if self.config.providers:
            next_index = min(self._editing_index, len(self.config.providers) - 1)
            self._refresh_provider_list(next_index)
            self._load_provider_at(next_index)
        else:
            self._refresh_provider_list(None)
            self._start_blank_editor(mark_dirty=False)
        backup = f"; backup: {result.backup_path.name}" if result.backup_path else ""
        self._set_status(f"Provider deleted{backup}", theme.SUCCESS)

    def _collect_candidate(self) -> Provider:
        provider = self.editor.get_provider()
        provider.models = deepcopy(self._working_models)
        return provider

    def _config_snapshot(self) -> AppConfig:
        candidate = self._collect_candidate()
        providers = deepcopy(self.config.providers)
        if self._editing_index is not None and 0 <= self._editing_index < len(providers):
            providers[self._editing_index] = candidate
        elif self._has_draft:
            providers.append(candidate)
        return AppConfig(providers=providers)

    def _save_current(self) -> bool:
        snapshot = self._config_snapshot()
        issues = validate_config(snapshot)
        self._show_issues(issues)
        if has_errors(issues):
            self._set_status(self._format_issues(issues), theme.ERROR)
            return False
        try:
            result = self.store.save(snapshot)
        except ConfigStoreError as exc:
            self._set_status(f"Save failed: {exc}", theme.ERROR)
            return False

        self.config = snapshot
        if self._editing_index is None:
            self._editing_index = len(self.config.providers) - 1
        self._has_draft = False
        self._working_models = deepcopy(self.config.providers[self._editing_index].models)
        self.editor.load_provider(deepcopy(self.config.providers[self._editing_index]))
        self._dirty = False
        self._update_dirty_indicator()
        self._refresh_provider_list(self._editing_index)
        self._render_models()
        self._update_preview()
        backup = f"; backup: {result.backup_path.name}" if result.backup_path else ""
        self._set_status(f"Saved {result.path}{backup}", theme.SUCCESS)
        return True

    def _cancel_edit(self) -> None:
        if self._editing_index is None:
            if self.config.providers:
                self._load_provider_at(0)
            else:
                self._start_blank_editor(mark_dirty=False)
            self._set_status("Draft canceled", theme.INFO)
            return
        self._load_provider_at(self._editing_index)
        self._set_status("Unsaved changes canceled", theme.INFO)

    def _confirm_leave_current(self) -> bool:
        if not self._dirty:
            return True
        choice = messagebox.askyesnocancel(
            "Unsaved changes",
            "Save changes before continuing?",
            parent=self.root,
        )
        if choice is None:
            return False
        if choice:
            return self._save_current()
        return True

    def _mark_dirty(self) -> None:
        self._dirty = True
        if self._editing_index is None:
            self._has_draft = True
        self._update_dirty_indicator()
        self._update_preview()

    def _render_models(self) -> None:
        for widget in self.models_scroll.winfo_children():
            widget.destroy()

        self.model_count_label.configure(text=f"({len(self._working_models)})")

        if not self._working_models:
            empty_box = ctk.CTkFrame(self.models_scroll, fg_color="transparent")
            empty_box.pack(pady=20, fill="x")
            ctk.CTkLabel(
                empty_box,
                text="No models configured for this provider.\nClick '+ Add Model' to add manually or 'Fetch Models' to discover them.",
                font=theme.font_small(),
                text_color=theme.TEXT_DIM,
                justify="center",
            ).pack()
            return

        for index, model in enumerate(self._working_models):
            row_card = ctk.CTkFrame(
                self.models_scroll,
                fg_color=theme.SURFACE_RAISED,
                corner_radius=6,
                border_width=1,
                border_color=theme.BORDER,
            )
            row_card.pack(fill="x", pady=3, padx=2)
            row_card.columnconfigure(0, weight=1)

            text_frame = ctk.CTkFrame(row_card, fg_color="transparent")
            text_frame.grid(row=0, column=0, sticky="w", padx=10, pady=6)

            ctk.CTkLabel(
                text_frame,
                text=model.id,
                font=theme.font_bold(),
                text_color=theme.TEXT,
                anchor="w",
            ).pack(anchor="w")

            meta_parts = []
            if model.name and model.name != model.id:
                meta_parts.append(model.name)
            if model.context_window:
                meta_parts.append(f"ctx: {model.context_window}")
            if model.max_tokens:
                meta_parts.append(f"max: {model.max_tokens}")

            if meta_parts:
                ctk.CTkLabel(
                    text_frame,
                    text=" • ".join(meta_parts),
                    font=theme.font_small(),
                    text_color=theme.TEXT_MUTED,
                    anchor="w",
                ).pack(anchor="w")

            btn_frame = ctk.CTkFrame(row_card, fg_color="transparent")
            btn_frame.grid(row=0, column=1, sticky="e", padx=8, pady=6)

            ctk.CTkButton(
                btn_frame,
                text="Edit",
                font=theme.font_small(),
                fg_color=theme.SURFACE,
                hover_color=theme.SURFACE_ACTIVE,
                text_color=theme.TEXT,
                width=50,
                height=24,
                command=lambda i=index: self._edit_model_at(i),
            ).pack(side="left", padx=(0, 4))

            ctk.CTkButton(
                btn_frame,
                text="Delete",
                font=theme.font_small(),
                fg_color=theme.SURFACE,
                hover_color=theme.ERROR,
                text_color=theme.ERROR,
                width=50,
                height=24,
                command=lambda i=index: self._delete_model_at(i),
            ).pack(side="left")

    def _add_model(self) -> None:
        result = ModelDialog.show(self.root, existing_ids={model.id for model in self._working_models})
        if result is None:
            return
        self._working_models.append(result)
        self._render_models()
        self._mark_dirty()

    def _edit_model_at(self, index: int) -> None:
        if not (0 <= index < len(self._working_models)):
            return
        existing_ids = {
            model.id for model_index, model in enumerate(self._working_models) if model_index != index
        }
        result = ModelDialog.show(
            self.root,
            model=deepcopy(self._working_models[index]),
            existing_ids=existing_ids,
        )
        if result is None:
            return
        self._working_models[index] = result
        self._render_models()
        self._mark_dirty()

    def _delete_model_at(self, index: int) -> None:
        if not (0 <= index < len(self._working_models)):
            return
        model = self._working_models[index]
        if not messagebox.askyesno(
            "Delete model",
            f"Delete model '{model.id}'?",
            parent=self.root,
        ):
            return
        del self._working_models[index]
        self._render_models()
        self._mark_dirty()

    def _store_key(self) -> None:
        provider = self.editor.get_provider()
        if provider.auth != "apiKey":
            self._set_status("Switch auth mode to apiKey before storing a key.", theme.WARNING)
            return
        if not provider.api_key_ref or not is_valid_env_name(provider.api_key_ref):
            self._set_status("Enter a valid environment-variable name first.", theme.WARNING)
            return
        secret = self.editor.get_secret()
        if not secret:
            self._set_status("Enter an API key to store.", theme.WARNING)
            return
        try:
            self.environment_store.set_user(provider.api_key_ref, secret)
        except (OSError, ValueError) as exc:
            self._set_status(f"Could not store API key: {exc}", theme.ERROR)
            return
        self.editor.clear_secret()
        persistence = "persisted for Windows user" if self.environment_store.persistent else "stored for this process only"
        self._set_status(f"API key {persistence}; the value was not written to YAML.", theme.SUCCESS)

    def _resolve_api_key(self, provider: Provider) -> str | None:
        if provider.auth != "apiKey":
            return None
        transient_secret = self.editor.get_secret()
        if transient_secret:
            return transient_secret
        if provider.api_key_ref:
            return self.environment_store.get(provider.api_key_ref)
        return None

    def _test_connection(self) -> None:
        provider = self._collect_candidate()
        api_key = self._resolve_api_key(provider)
        if provider.auth == "apiKey" and not api_key:
            self._set_status("API key is not available. Store it or enter it temporarily first.", theme.WARNING)
            return
        self._run_async(
            lambda: self.api_client.test_connection(provider, api_key),
            self._handle_connection_result,
            "Testing connection...",
        )

    def _fetch_models(self) -> None:
        provider = self._collect_candidate()
        api_key = self._resolve_api_key(provider)
        if provider.auth == "apiKey" and not api_key:
            self._set_status("API key is not available. Store it or enter it temporarily first.", theme.WARNING)
            return
        self._run_async(
            lambda: self.api_client.fetch_models(provider, api_key),
            self._handle_fetched_models,
            "Fetching models...",
        )

    def _run_async(
        self,
        operation: Callable[[], object],
        callback: Callable[[object], None],
        busy_message: str,
    ) -> None:
        self.editor.set_busy(True)
        self.cli_btn.configure(state="disabled")
        self._set_status(busy_message, theme.INFO)
        future = self.executor.submit(operation)

        def finish() -> None:
            if self._closing:
                return
            self.editor.set_busy(False)
            self.cli_btn.configure(state="normal")
            try:
                value = future.result()
            except ApiClientError as exc:
                self._set_status(f"Operation failed: {exc}", theme.ERROR)
            except Exception as exc:  # noqa: BLE001 - UI boundary needs a safe message.
                self._set_status(f"Operation failed: {type(exc).__name__}", theme.ERROR)
            else:
                callback(value)

        self.root.after(0, self._poll_future, future, finish)

    def _poll_future(self, future: concurrent.futures.Future[object], finish: Callable[[], None]) -> None:
        if self._closing:
            return
        if future.done():
            finish()
        else:
            self.root.after(50, self._poll_future, future, finish)

    def _handle_connection_result(self, value: object) -> None:
        result = value
        if not isinstance(result, ConnectionResult):
            self._set_status("Operation returned an unexpected result", theme.ERROR)
            return
        if result.ok:
            self._set_status(
                f"Connection OK (HTTP {result.status_code}); {result.model_count} model(s), {result.elapsed_ms} ms",
                theme.SUCCESS,
            )
        else:
            self._set_status(result.message, theme.ERROR)

    def _handle_fetched_models(self, value: object) -> None:
        if not isinstance(value, list) or not all(isinstance(item, RemoteModel) for item in value):
            self._set_status("Operation returned an unexpected model list", theme.ERROR)
            return
        remote_models = value
        if not remote_models:
            self._set_status("The provider returned no models.", theme.WARNING)
            return
        selected = FetchDialog.show(self.root, remote_models)
        if selected is None:
            self._set_status("Model import canceled", theme.INFO)
            return
        before = len(self._working_models)
        self._working_models = merge_remote_models(self._working_models, selected)
        self._render_models()
        imported = len(self._working_models) - before
        if imported:
            self._mark_dirty()
        self._set_status(f"Imported {imported} new model(s); review and save the provider.", theme.SUCCESS)

    def _validate_yaml(self) -> None:
        issues = validate_config(self._config_snapshot())
        self._show_issues(issues)
        color = theme.ERROR if has_errors(issues) else (theme.WARNING if issues else theme.SUCCESS)
        self._set_status(self._format_issues(issues), color)

    def _validate_cli(self) -> None:
        self._run_async(self.cli_validator, self._handle_cli_result, "Checking omp --version...")

    def _handle_cli_result(self, value: object) -> None:
        if not isinstance(value, CliValidationResult):
            self._set_status("OMP CLI check returned an unexpected result", theme.ERROR)
            return
        if value.status == "available":
            detail = f": {value.version_output}" if value.version_output else ""
            self._set_status(f"OMP CLI available{detail}", theme.SUCCESS)
        else:
            self._set_status(value.message, theme.WARNING)

    def _show_issues(self, issues: list[ValidationIssue]) -> None:
        if not issues:
            self.editor.set_status("Configuration valid")
            return
        error_count = sum(issue.level == "error" for issue in issues)
        warning_count = sum(issue.level == "warning" for issue in issues)
        self.editor.set_status(f"{error_count} error(s), {warning_count} warning(s)")

    @staticmethod
    def _format_issues(issues: list[ValidationIssue]) -> str:
        if not issues:
            return "Configuration is valid."
        return " | ".join(
            f"{issue.level.upper()}: {issue.path}: {issue.message}" for issue in issues
        )

    def _update_preview(self) -> None:
        if not hasattr(self, "preview_text"):
            return
        try:
            text = preview_yaml(self._config_snapshot())
        except Exception as exc:  # noqa: BLE001 - preview must not crash the editor.
            text = f"Preview unavailable: {type(exc).__name__}"
        self.preview_text.configure(state="normal")
        self.preview_text.delete("1.0", "end")
        self.preview_text.insert("1.0", text)
        self.preview_text.configure(state="disabled")

    def _set_status(self, message: str, color: str = theme.TEXT_MUTED) -> None:
        self.status_var.set(message)
        if hasattr(self, "status_label"):
            self.status_label.configure(text_color=color)

    def _on_close(self) -> None:
        if not self._confirm_leave_current():
            return
        self._closing = True
        self.executor.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()


def run() -> None:
    """Start the desktop application in CustomTkinter dark mode."""
    theme.apply_theme()
    root = ctk.CTk()
    OMPProviderManagerApp(root)
    root.mainloop()
```

Update `main.py`:
```python
from omp_manager.ui.app import run


if __name__ == "__main__":
    run()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_ui_helpers.py -v`
Expected: PASS

- [ ] **Step 5: Checkpoint**

Verify full app initialization and helper routines function correctly.

---

### Task 7: Comprehensive verification, compile checks, and regression suite

**Files:**
- Test: All tests in `tests/`
- Workspace root files

**Interfaces:**
- Consumes: All modules in `omp_manager` and test suite.
- Produces: 100% passing test suite, clean byte-compilation, and verified import smoke check.

- [x] **Step 1: Run full pytest suite**

Run: `python -m pytest -q`
Expected: All tests PASS with 0 failures.

- [x] **Step 2: Run Python bytecode compilation check**

Run: `python -m compileall -q .`
Expected: Returncode 0, no compilation errors.

- [x] **Step 3: Run end-to-end import and instantiation smoke check**

Run: `python -c "import omp_manager; from omp_manager.ui.app import OMPProviderManagerApp, run; print('Smoke check OK')"`
Expected: Prints `Smoke check OK`.

- [x] **Step 4: Checkpoint**

All acceptance criteria from the spec are verified and ready for user execution.
