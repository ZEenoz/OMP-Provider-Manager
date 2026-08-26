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

        self.title_label = ctk.CTkLabel(
            title_bar,
            text="Provider Configuration",
            font=theme.font_heading(),
            text_color=theme.TEXT,
            anchor="w",
        )
        self.title_label.grid(row=0, column=0, sticky="w")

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

    def set_title(self, title: str) -> None:
        if hasattr(self, "title_label"):
            self.title_label.configure(text=title)

    def _auth_changed(self, _value: str = "") -> None:
        if self.auth_var.get() == "apiKey":
            self.auth_header_var.set(True)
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
