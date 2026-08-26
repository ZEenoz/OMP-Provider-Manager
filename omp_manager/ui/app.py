"""Main CustomTkinter window for OMP Provider Manager."""

from __future__ import annotations

import concurrent.futures
from collections.abc import Callable
from copy import deepcopy
from pathlib import Path
import sys
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk
from PIL import Image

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


def _resolve_asset(filename: str) -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidate = Path(sys._MEIPASS) / "omp_manager" / "assets" / filename
        if candidate.exists():
            return candidate
        candidate = Path(sys._MEIPASS) / "assets" / filename
        if candidate.exists():
            return candidate
    base_dir = Path(__file__).resolve().parent.parent
    candidate = base_dir / "assets" / filename
    if candidate.exists():
        return candidate
    root_assets = base_dir.parent / "assets" / filename
    if root_assets.exists():
        return root_assets
    return candidate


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
        self._cached_draft: Provider | None = None
        self._cached_draft_models: list[ModelEntry] = []
        self._cached_draft_secret: str = ""
        self._working_models: list[ModelEntry] = []
        self._startup_error = ""
        self._is_busy = False
        self._provider_buttons: list[ctk.CTkButton] = []
        self._draft_button: ctk.CTkButton | None = None
        self._pulse_timer_id: str | None = None
        self._pulse_phase: int = 0
        self._pulse_button: ctk.CTkButton | None = None
        self._logo_image: ctk.CTkImage | None = None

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

        icon_path = _resolve_asset("icon.ico")
        if icon_path.exists():
            try:
                self.root.iconbitmap(str(icon_path))
            except Exception:
                pass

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

        logo_png_path = _resolve_asset("logo.png")
        if logo_png_path.exists():
            try:
                pil_logo = Image.open(logo_png_path).resize((26, 26), Image.Resampling.LANCZOS)
                self._logo_image = ctk.CTkImage(light_image=pil_logo, dark_image=pil_logo, size=(26, 26))
                logo_lbl = ctk.CTkLabel(title_frame, image=self._logo_image, text="")
                logo_lbl.pack(side="left", padx=(0, 6))
            except Exception:
                pass

        ctk.CTkLabel(
            title_frame,
            text="OMP",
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

    def _start_pulse(self, button: ctk.CTkButton) -> None:
        self._pulse_button = button
        self._pulse_phase = 0
        if getattr(self, "_pulse_timer_id", None) is None and not getattr(self, "_closing", False):
            if hasattr(self, "root") and hasattr(self.root, "after"):
                self._tick_pulse()

    def _stop_pulse(self) -> None:
        if getattr(self, "_pulse_timer_id", None) is not None:
            if hasattr(self, "root") and hasattr(self.root, "after_cancel"):
                try:
                    self.root.after_cancel(self._pulse_timer_id)
                except Exception:
                    pass
            self._pulse_timer_id = None
        self._pulse_button = None

    def _tick_pulse(self) -> None:
        self._pulse_timer_id = None
        if getattr(self, "_closing", False) or not getattr(self, "_pulse_button", None):
            return
        try:
            if not self._pulse_button.winfo_exists():
                self._pulse_button = None
                return
        except Exception:
            self._pulse_button = None
            return

        self._pulse_phase = (self._pulse_phase + 1) % 2
        if self._pulse_phase == 1:
            border_color = theme.PULSE_PURPLE_A
            fg_color = theme.PULSE_PURPLE_BG_A
            text_color = theme.PULSE_PURPLE_A
        else:
            border_color = theme.PULSE_PURPLE_B
            fg_color = theme.PULSE_PURPLE_BG_B
            text_color = "#E2D9F3"

        try:
            self._pulse_button.configure(
                border_color=border_color,
                fg_color=fg_color,
                text_color=text_color,
            )
        except Exception:
            self._pulse_button = None
            return

        if hasattr(self, "root") and hasattr(self.root, "after"):
            self._pulse_timer_id = self.root.after(450, self._tick_pulse)

    def _load_provider_at(self, index: int, *, preserve_draft: bool = False) -> None:
        self._stop_pulse()
        self._editing_index = index
        if not preserve_draft:
            self._has_draft = False
            self._cached_draft = None
            self._cached_draft_models = []
            self._cached_draft_secret = ""
        provider = self.config.providers[index]
        self._working_models = deepcopy(provider.models)
        self.editor.load_provider(deepcopy(provider))
        self.editor.set_title(f"Provider: {provider.id}")
        self._render_models()
        self._dirty = False
        self._update_dirty_indicator()
        self._select_provider_item(index)
        self._update_preview()

    def _start_blank_editor(self, *, mark_dirty: bool) -> None:
        self._stop_pulse()
        self._editing_index = None
        self._has_draft = mark_dirty
        self._cached_draft = None
        self._cached_draft_models = []
        self._cached_draft_secret = ""
        self._working_models = []
        self.editor.load_provider(None)
        self.editor.set_title("New Provider (Draft)" if mark_dirty else "Provider Configuration")
        self._render_models()
        self._dirty = mark_dirty
        self._update_dirty_indicator()
        self._select_provider_item(None)
        self._update_preview()

    def _resume_draft(self) -> None:
        self._editing_index = None
        self._has_draft = True
        if self._cached_draft is not None:
            draft_provider = deepcopy(self._cached_draft)
            self._working_models = deepcopy(self._cached_draft_models)
            self.editor.load_provider(draft_provider)
            if self._cached_draft_secret and hasattr(self.editor, "secret_var"):
                self.editor.secret_var.set(self._cached_draft_secret)
        else:
            self._working_models = []
            self.editor.load_provider(None)

        draft_id = (
            self.editor.id_var.get().strip()
            if hasattr(self.editor, "id_var")
            else "new-provider"
        )
        self.editor.set_title(f"New Provider ({draft_id or 'new-provider'}) (Draft)")
        self._render_models()
        self._dirty = True
        self._update_dirty_indicator()
        self._refresh_provider_list(None)
        self._update_preview()
        self._set_status("Resumed editing draft provider.", theme.INFO)

    def _update_dirty_indicator(self) -> None:
        if hasattr(self, "dirty_indicator"):
            if self._dirty:
                self.dirty_indicator.configure(text="● Unsaved Changes", text_color=theme.WARNING)
            else:
                self.dirty_indicator.configure(text="● Saved", text_color=theme.SUCCESS)

    def _select_provider_item(self, index: int | None) -> None:
        self._refresh_provider_list(index)

    def _refresh_provider_list(self, selected_index: int | None = None) -> None:
        if not hasattr(self, "provider_scroll"):
            return

        self._stop_pulse()
        for widget in self.provider_scroll.winfo_children():
            widget.destroy()

        self._provider_buttons = []
        self._draft_button = None
        saved_count = len(self.config.providers) if hasattr(self, "config") and self.config else 0
        has_active_draft = self._has_draft
        is_editing_saved = self._editing_index is not None and self._dirty

        if has_active_draft:
            count_text = f"{saved_count} saved (+1 draft)"
        elif is_editing_saved:
            count_text = f"{saved_count} saved (1 editing)"
        else:
            count_text = f"{saved_count} saved"

        if hasattr(self, "provider_count_label"):
            self.provider_count_label.configure(text=count_text)

        if not self.config.providers and not has_active_draft:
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

        self.delete_provider_btn.configure(
            state="normal" if (selected_index is not None or self._editing_index is not None) and not self._is_busy else "disabled"
        )

        pulse_target: ctk.CTkButton | None = None

        for idx, provider in enumerate(self.config.providers):
            is_selected = (idx == selected_index and self._editing_index is not None)
            is_this_editing = (is_selected and self._dirty)

            if is_this_editing:
                btn_text = f"✏️ {provider.id} (Editing)"
                btn_fg = theme.PULSE_PURPLE_BG_A
                btn_border = theme.PULSE_PURPLE_A
                btn_text_color = theme.PULSE_PURPLE_A
                border_width = 2
            elif is_selected:
                btn_text = f"✓ {provider.id}"
                btn_fg = theme.SURFACE_ACTIVE
                btn_border = theme.ACCENT
                btn_text_color = theme.ACCENT
                border_width = 1
            else:
                btn_text = f"✓ {provider.id}"
                btn_fg = theme.SURFACE_RAISED
                btn_border = theme.BORDER
                btn_text_color = theme.TEXT
                border_width = 1

            btn = ctk.CTkButton(
                self.provider_scroll,
                text=btn_text,
                font=theme.font_bold() if is_selected else theme.font_body(),
                fg_color=btn_fg,
                hover_color=theme.SURFACE_ACTIVE,
                border_width=border_width,
                border_color=btn_border,
                text_color=btn_text_color,
                anchor="w",
                state="disabled" if self._is_busy else "normal",
                command=lambda i=idx: self._on_provider_clicked(i),
            )
            btn.pack(fill="x", pady=2)
            self._provider_buttons.append(btn)
            if is_this_editing:
                pulse_target = btn

        if has_active_draft:
            if self._editing_index is None:
                draft_id = (
                    self.editor.id_var.get().strip()
                    if hasattr(self.editor, "id_var")
                    else "new-provider"
                )
                draft_text = f"⚡ {draft_id or 'new-provider'} (Drafting...)"
                draft_fg = theme.PULSE_PURPLE_BG_A
                draft_border = theme.PULSE_PURPLE_A
                draft_text_color = theme.PULSE_PURPLE_A
                border_width = 2
            else:
                draft_id = (
                    self._cached_draft.id
                    if self._cached_draft and self._cached_draft.id
                    else "new-provider"
                )
                draft_text = f"⚡ {draft_id or 'new-provider'} (Draft in progress)"
                draft_fg = theme.SURFACE_RAISED
                draft_border = theme.PULSE_PURPLE_B
                draft_text_color = theme.PULSE_PURPLE_A
                border_width = 1

            draft_btn = ctk.CTkButton(
                self.provider_scroll,
                text=draft_text,
                font=theme.font_bold(),
                fg_color=draft_fg,
                hover_color=theme.PULSE_PURPLE_BG_B,
                border_width=border_width,
                border_color=draft_border,
                text_color=draft_text_color,
                anchor="w",
                state="disabled" if self._is_busy else "normal",
                command=self._on_draft_clicked,
            )
            draft_btn.pack(fill="x", pady=2)
            self._provider_buttons.append(draft_btn)
            self._draft_button = draft_btn
            if self._editing_index is None:
                pulse_target = draft_btn

        if pulse_target:
            self._start_pulse(pulse_target)

    def _on_provider_clicked(self, new_index: int) -> None:
        if new_index == self._editing_index and not self._has_draft:
            return

        # If currently drafting, cache current draft in memory so it's not lost
        if self._editing_index is None and self._has_draft:
            self._cached_draft = self._collect_candidate()
            self._cached_draft_models = deepcopy(self._working_models)
            self._cached_draft_secret = self.editor.get_secret()
            self._load_provider_at(new_index, preserve_draft=True)
            return

        # If currently editing an existing saved provider with unsaved changes
        if not self._confirm_leave_current():
            return
        self._load_provider_at(new_index, preserve_draft=False)

    def _on_draft_clicked(self) -> None:
        if self._editing_index is None and self._has_draft:
            return
        if not self._confirm_leave_current():
            return
        self._resume_draft()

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
        self._cached_draft = None
        self._cached_draft_models = []
        self._cached_draft_secret = ""
        self._start_blank_editor(mark_dirty=True)
        self.editor.id_var.set(candidate_id)
        self._refresh_provider_list(None)
        self._set_status("New provider draft. Complete the fields and save it.", theme.INFO)

    def _delete_provider(self) -> None:
        if self._editing_index is None:
            # If in draft mode, cancel draft
            if self._has_draft:
                self._cancel_edit()
            else:
                self._set_status("There is no saved provider to delete.", theme.WARNING)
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
            self._load_provider_at(next_index, preserve_draft=self._has_draft)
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
            if self._has_draft and self._cached_draft is not None:
                providers.append(deepcopy(self._cached_draft))
        elif self._has_draft:
            providers.append(candidate)
        return AppConfig(providers=providers)

    def _save_current(self) -> bool:
        candidate = self._collect_candidate()

        # If editing an existing provider and the ID changed to a new ID, check intent
        if self._editing_index is not None and 0 <= self._editing_index < len(self.config.providers):
            original_id = self.config.providers[self._editing_index].id
            if candidate.id != original_id:
                existing_ids = {p.id for i, p in enumerate(self.config.providers) if i != self._editing_index}
                if candidate.id not in existing_ids:
                    choice = messagebox.askyesnocancel(
                        "Provider ID Changed",
                        f"You changed the Provider ID from '{original_id}' to '{candidate.id}'.\n\n"
                        f"• Click 'Yes' to RENAME '{original_id}' to '{candidate.id}'\n"
                        f"• Click 'No' to SAVE AS A NEW PROVIDER (keeping '{original_id}')\n"
                        f"• Click 'Cancel' to abort saving",
                        parent=self.root,
                    )
                    if choice is None:
                        return False
                    if choice is False:
                        # Save as new provider instead of overwriting original
                        self._editing_index = None
                        self._has_draft = True

        snapshot = self._config_snapshot()
        issues = validate_config(snapshot)
        self._show_issues(issues)
        if has_errors(issues):
            formatted_issues = self._format_issues(issues)
            self._set_status(formatted_issues, theme.ERROR)
            error_lines = "\n".join(
                f"• {issue.path}: {issue.message}"
                for issue in issues
                if issue.level == "error"
            )
            messagebox.showwarning(
                "Cannot Save Provider",
                f"Please fix the following validation errors before saving:\n\n{error_lines}",
                parent=self.root,
            )
            return False
        try:
            result = self.store.save(snapshot)
        except ConfigStoreError as exc:
            self._set_status(f"Save failed: {exc}", theme.ERROR)
            messagebox.showerror(
                "Save Failed",
                f"Could not save configuration:\n{exc}",
                parent=self.root,
            )
            return False

        self.config = snapshot
        if self._editing_index is None:
            self._editing_index = len(self.config.providers) - 1
        self._has_draft = False
        self._cached_draft = None
        self._cached_draft_models = []
        self._cached_draft_secret = ""
        saved_provider = self.config.providers[self._editing_index]
        self._working_models = deepcopy(saved_provider.models)
        self.editor.load_provider(deepcopy(saved_provider))
        self.editor.set_title(f"Provider: {saved_provider.id}")
        self._dirty = False
        self._update_dirty_indicator()
        self._stop_pulse()
        self._refresh_provider_list(self._editing_index)
        self._render_models()
        self._update_preview()
        backup = f"; backup: {result.backup_path.name}" if result.backup_path else ""
        self._set_status(f"Saved {result.path}{backup}", theme.SUCCESS)
        return True

    def _cancel_edit(self) -> None:
        self._stop_pulse()
        self._has_draft = False
        self._cached_draft = None
        self._cached_draft_models = []
        self._cached_draft_secret = ""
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
        if getattr(self, "_editing_index", None) is None:
            self._has_draft = True
        self._update_dirty_indicator()
        if getattr(self, "_editing_index", None) is None and getattr(self, "_has_draft", False):
            if (
                getattr(self, "_draft_button", None) is not None
                and hasattr(self._draft_button, "winfo_exists")
                and self._draft_button.winfo_exists()
            ):
                draft_id = (
                    self.editor.id_var.get().strip()
                    if hasattr(self, "editor") and hasattr(self.editor, "id_var")
                    else "new-provider"
                )
                self._draft_button.configure(text=f"⚡ {draft_id or 'new-provider'} (Drafting...)")
            elif hasattr(self, "provider_scroll"):
                self._refresh_provider_list(None)
        elif getattr(self, "_editing_index", None) is not None:
            idx = self._editing_index
            if hasattr(self, "_provider_buttons") and 0 <= idx < len(self._provider_buttons):
                btn = self._provider_buttons[idx]
                if hasattr(btn, "winfo_exists") and btn.winfo_exists():
                    curr_id = (
                        self.editor.id_var.get().strip()
                        if hasattr(self, "editor") and hasattr(self.editor, "id_var")
                        else ""
                    ) or self.config.providers[idx].id
                    btn.configure(text=f"✏️ {curr_id} (Editing)")
                    if getattr(self, "_pulse_button", None) != btn:
                        self._start_pulse(btn)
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
            if getattr(model, "supports_reasoning", False):
                meta_parts.append("🧠 Reasoning")
            if getattr(model, "supports_images", False):
                meta_parts.append("🖼️ Image")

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

    def _set_busy_state(self, is_busy: bool) -> None:
        self._is_busy = is_busy
        self.editor.set_busy(is_busy)
        self.cli_btn.configure(state="disabled" if is_busy else "normal")
        self.add_provider_btn.configure(state="disabled" if is_busy else "normal")
        self.delete_provider_btn.configure(
            state="disabled" if is_busy or self._editing_index is None else "normal"
        )
        if hasattr(self, "_provider_buttons"):
            for btn in self._provider_buttons:
                try:
                    btn.configure(state="disabled" if is_busy else "normal")
                except Exception:  # noqa: BLE001
                    pass

    def _run_async(
        self,
        operation: Callable[[], object],
        callback: Callable[[object], None],
        busy_message: str,
    ) -> None:
        self._set_busy_state(True)
        self._set_status(busy_message, theme.INFO)
        future = self.executor.submit(operation)

        def finish() -> None:
            if self._closing:
                return
            self._set_busy_state(False)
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
        self._stop_pulse()
        self.executor.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()


def run() -> None:
    """Start the desktop application in CustomTkinter dark mode."""
    theme.apply_theme()
    root = ctk.CTk()
    OMPProviderManagerApp(root)
    root.mainloop()
